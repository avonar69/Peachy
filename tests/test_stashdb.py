"""隔离验证 StashDB 查询、复核、来源归属及图片选项，不连接真实服务。"""
import copy
import io
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from PIL import Image

from peach import stashdb, stashdb_client, stashdb_matching
from peach.entities import upsert_asset_entity
from peach.http import HttpResponse
from peach.migrations import upgrade
from peach.repository import LedgerDatabase
from peach.western_artwork import artwork_cast_size
from peach.settings_file import PeachConfig

SCENE = '11111111-1111-4111-8111-111111111111'
ACTOR = '22222222-2222-4222-8222-222222222222'
STUDIO = '33333333-3333-4333-8333-333333333333'


def scene(identity=SCENE, **values):
    return {'id': identity, 'title': 'A summer scene', 'release_date': '2026-10-22', 'duration': 1200,
        'deleted': False, 'studio': {'id': STUDIO, 'name': 'Evil Angel', 'parent': None},
        'images': [{'url': 'https://stashdb.org/images/scene.jpg', 'width': 800, 'height': 450}],
        'performers': [{'as': 'Jane Alias', 'performer': {'id': ACTOR, 'name': 'Jane Doe', 'aliases': ['Jane Alias'],
            'disambiguation': None, 'deleted': False, 'images': [{'url': 'https://stashdb.org/images/actor.jpg', 'width': 500, 'height': 800}]}}], **values}


class StashDBTests(unittest.TestCase):
    def test_entity_feedback_averages_only_rated_active_videos_and_deduplicates_links(self):
        from peach.web_entity_feedback import summaries, attach
        with self.database.write_transaction() as connection:
            connection.execute("UPDATE asset SET rating=40 WHERE id=1")
            for identity, rating, medium, disposal in [(2,80,'video',None),(3,None,'video',None),
                    (4,0,'video',None),(5,100,'image',None),(6,100,'video','trash'),(7,100,'video','vanished')]:
                connection.execute("INSERT INTO asset(id,location,path,name,medium,rating,disposal,feedback) VALUES(?,'local',?,?,?, ?,?,'dislike')",
                    (identity, f'R:\\{identity}.mp4', f'{identity}.mp4', medium, rating, disposal))
            for identity in range(1,8):
                actor = upsert_asset_entity(connection, kind='performer', name='Example Actor', asset_id=identity, role='performer', source='test')
                studio = upsert_asset_entity(connection, kind='studio', name='Example Studio', asset_id=identity, role='studio', source='test')
            upsert_asset_entity(connection, kind='performer', name='Example Actor', asset_id=1, role='performer', source='test:second')
            label = upsert_asset_entity(connection, kind='studio', name='Example Label', asset_id=1, role='studio', source='test')
            connection.execute("INSERT INTO label_maker(label_id,maker_id,source,checked_at) VALUES(?,?,'test','t')", (label,studio))
            connection.execute("INSERT INTO asset_preference(profile_id,asset_id,liked,updated_at) VALUES('local-default',3,1,'t')")
            expected = dict(average_stars=3.0, rated_count=2, thumbs_up=1, thumbs_down=3)
            self.assertEqual(summaries(connection,'performer',[actor])[actor], expected)
            self.assertEqual(summaries(connection,'studio',[studio])[studio], expected)
            self.assertEqual(summaries(connection,'studio',[label])[label]['average_stars'], 2.0)
            rows = [{'entity_id':actor}]
            attach(connection,'performer',rows)
            self.assertEqual(rows[0]['scene_feedback'], expected)
            connection.execute('UPDATE asset SET rating=NULL')
            self.assertEqual(summaries(connection,'performer',[actor])[actor],
                dict(average_stars=None,rated_count=0,thumbs_up=1,thumbs_down=3))
            self.assertEqual(summaries(connection,'performer',[-1])[-1],
                dict(average_stars=None,rated_count=0,thumbs_up=0,thumbs_down=0))
            self.assertEqual(summaries(connection,'creator',[actor]), {})
        from peach.web_state import WebContract
        from peach.web_entity import q_entity, q_index
        contract = WebContract(self.database.db_path, database=self.database)
        profile = q_entity(contract, {'kind':'performer','name':'Example Actor'})
        indexed = q_index(contract, 'performers')['items']
        self.assertEqual(profile['scene_feedback'], indexed[0]['scene_feedback'])
        self.assertEqual(profile['scene_feedback']['thumbs_up'], 1)

    def test_recent_scan_uses_import_time_and_preserves_frozen_scope(self):
        from peach.matching_jobs import recent_assets
        with self.database.write_transaction() as connection:
            connection.execute("UPDATE asset SET first_seen=datetime('now','localtime','-3 days') WHERE id=1")
            connection.execute("INSERT INTO asset(id,location,path,name,medium,first_seen) VALUES(2,'local','R:\\old.mp4','old.mp4','video',datetime('now','localtime','-20 days'))")
        self.assertEqual([row['id'] for row in recent_assets(self.database, 7)], [1])
        self.assertEqual([row['id'] for row in recent_assets(self.database, 30)], [1, 2])
        self.assertEqual([row['id'] for row in recent_assets(self.database, 7, [2])], [2])

    def test_bulk_actor_addition_preserves_cast_and_studio_is_manual(self):
        from peach import web_batch_metadata
        with self.database.write_transaction() as connection:
            upsert_asset_entity(connection, kind='performer', name='Existing Actor', asset_id=1, role='performer', source='scan:filename-actors')
            web_batch_metadata.apply(connection, [1], 'actor', {'name': 'New Actor'}, None)
            web_batch_metadata.apply(connection, [1], 'studio', {'name': 'Example Studio'}, None)
            cast = {row[0] for row in connection.execute("SELECT e.canonical_name FROM entity e JOIN asset_entity ae ON ae.entity_id=e.id WHERE ae.asset_id=1 AND e.kind='performer'")}
            self.assertEqual(cast, {'Existing Actor', 'New Actor'})
            row = connection.execute('SELECT studio,field_owners FROM asset WHERE id=1').fetchone()
            self.assertEqual(row['studio'], 'Example Studio')
            self.assertEqual(json.loads(row['field_owners'])['studio'], 'user:manual')
    def test_quick_matching_applies_saved_score_without_search_or_changing_default(self):
        from peach import stashdb_quick
        from peach.fsutil import atomic_write_text
        stashdb_client.save_settings(self.config, {'minimum_confidence': 100, 'auto_apply': False,
            'actor_images': False, 'scene_images': False, 'fingerprint_matching': True})
        with self.database.read_connection() as connection:
            token = stashdb.asset_evidence(connection, 1)[2]
        match = {'id': SCENE, 'score': .65, 'conflict': False, 'reasons': ['Studio matches']}
        atomic_write_text(self.config.directory('state') / 'stashdb-review/1.json',
            json.dumps({'token': token, 'candidates': [match], 'truncated': False}))
        self.calls.clear()
        with mock.patch('peach.stashdb_client.Client', return_value=self.client()), \
             mock.patch('peach.stashdb.fingerprint_evidence', side_effect=AssertionError('no file hashing')), \
             mock.patch('peach.stashdb_matching._folder_evidence', side_effect=AssertionError('no actor search')):
            result = stashdb_quick.run(self.config, self.database, [{'id': 1, 'name': 'scene'}], minimum=64,
                progress=mock.Mock(), issue=mock.Mock(), active=lambda: True, previous={})
        self.assertEqual(result['stashdb_applied'], 1)
        queries = [json.loads(call.body)['query'] for call in self.calls]
        self.assertEqual(len(queries), 1)
        self.assertIn('findScene', queries[0])
        self.assertEqual(stashdb_client.settings(self.config)['minimum_confidence'], 100)
        record = json.loads((self.config.directory('state') / 'stashdb-matches/1.json').read_text(encoding='utf-8'))
        self.assertEqual(record['match']['score'], .65)
        self.assertFalse((self.config.directory('state') / 'stashdb-review/1.json').exists())

    def test_quick_matching_leaves_ambiguous_incomplete_conflicting_and_low_scores(self):
        from peach.stashdb_quick import candidate, threshold
        match = {'id': SCENE, 'score': .65, 'conflict': False}
        self.assertEqual(candidate({'candidates': [match]}, 64), match)
        for preview in (
            {'candidates': [match], 'truncated': True},
            {'candidates': [match, {**match, 'id': ACTOR}]},
            {'candidates': [{**match, 'conflict': True}]},
            {'candidates': [{**match, 'reasons': ['Studio differs']}]},
            {'candidates': [{**match, 'score': .63}]},
        ):
            with self.subTest(preview=preview):
                self.assertIsNone(candidate(preview, 64))
        for value in (-1, 101, True, '64', None, 64.5):
            with self.assertRaises(ValueError):
                threshold(value)

    def test_quick_matching_skips_stale_receipts_without_network(self):
        from peach import stashdb_quick
        from peach.fsutil import atomic_write_text
        atomic_write_text(self.config.directory('state') / 'stashdb-review/1.json', json.dumps({
            'token': 'stale', 'candidates': [{'id': SCENE, 'score': 1}]}))
        client = mock.Mock()
        with mock.patch('peach.stashdb_client.Client', return_value=client):
            result = stashdb_quick.run(self.config, self.database, [{'id': 1, 'name': 'scene'}], minimum=64,
                progress=mock.Mock(), issue=mock.Mock(), active=lambda: True, previous={})
        self.assertEqual(result, {'stashdb_applied': 0, 'stashdb_skipped': 1})
        client.scene.assert_not_called()
        client.scenes.assert_not_called()
        with self.database.read_connection() as connection:
            token = stashdb.asset_evidence(connection, 1)[2]
        atomic_write_text(self.config.directory('state') / 'stashdb-review/1.json', json.dumps({
            'token': token, 'candidates': [{'id': SCENE, 'score': 1}]}))
        client.scene.side_effect = InterruptedError('cancelled')
        issue = mock.Mock()
        with mock.patch('peach.stashdb_client.Client', return_value=client), self.assertRaises(InterruptedError):
            stashdb_quick.run(self.config, self.database, [{'id': 1, 'name': 'scene'}], minimum=64,
                progress=mock.Mock(), issue=issue, active=lambda: True, previous={})
        issue.assert_not_called()

    def test_quick_job_snapshots_threshold_and_eligible_scope_without_discovery(self):
        from dataclasses import replace
        from peach import web_library_processing, library_processing
        from peach.fsutil import atomic_write_text
        config = replace(self.config, present=True, data_root_found=True, locations={'local': (r'R:\media',)})
        with self.database.read_connection() as connection:
            token = stashdb.asset_evidence(connection, 1)[2]
        atomic_write_text(config.directory('state') / 'stashdb-review/1.json', json.dumps({
            'token': token, 'candidates': [{'id': SCENE, 'score': .65, 'conflict': False}]}))
        job = mock.Mock()
        job.snapshot.return_value = {}
        contract = SimpleNamespace(database=self.database, db_path=self.database.db_path, library_processing_job=job)
        with mock.patch('peach.settings_file.active', return_value=config):
            web_library_processing.w_library_processing(contract, {'stage': 'stashdb_quick', 'quick_threshold': 64})
        request = job.start.call_args.kwargs
        self.assertEqual(request['recovery']['quick_threshold'], 64)
        self.assertEqual(request['recovery']['asset_ids'], [1])
        self.assertEqual(request['initial']['estimate_file_count'], 1)
        with mock.patch('peach.stashdb_client.Client', return_value=self.client()), \
             mock.patch.object(library_processing, '_scan_sources', side_effect=AssertionError('no discovery')):
            result = library_processing.process_library(config, self.database.db_path,
                self.root / 'candidates', self.root / 'covers', database=self.database,
                stage='stashdb_quick', asset_ids=[1], quick_threshold=64)
        self.assertEqual(result['stashdb_applied'], 1)
        self.assertEqual(result['quick_threshold'], 64)
        self.assertEqual(result['status'], 'complete')

    def test_nearby_dates_have_decreasing_weight_and_only_distant_dates_conflict(self):
        from datetime import date, timedelta
        evidence = {'title': '', 'date': '2026-10-22', 'studio': 'Evil Angel', 'actors': ['Jane Doe'], 'duration': 1200}
        scores = []
        for days in (0, 1, 7, 14):
            for direction in (-1, 1):
                candidate = scene(release_date=(date(2026, 10, 22) + timedelta(days=days * direction)).isoformat())
                ranked = stashdb_matching.rank_scene(candidate, evidence)
                self.assertFalse(ranked['conflict'])
                self.assertGreaterEqual(ranked['score'], .64)
                self.assertIn('Release date matches' if days == 0 else 'Release date is within 14 days', ranked['reasons'])
            scores.append(ranked['score'])
        self.assertEqual(scores, sorted(scores, reverse=True))
        self.assertEqual(len(set(scores)), 4)
        for released in ('2026-10-07', '2026-11-06'):
            self.assertTrue(stashdb_matching.rank_scene(scene(release_date=released), evidence)['conflict'])
        self.assertFalse(stashdb_matching.rank_scene(scene(release_date=''), evidence)['conflict'])

    def test_date_only_filename_and_studio_series_aliases_match(self):
        evidence = stashdb_matching.hints({'name': 'FamilyStrokes.21.06.24.mp4', 'duration': 1200}, ['Jane Doe'])
        self.assertEqual((evidence['studio'], evidence['date'], evidence['title']), ('FamilyStrokes', '2021-06-24', ''))
        candidate = scene(release_date='2021-06-24', studio={'id': STUDIO, 'name': 'Family Strokes: The Series'})
        result = stashdb_matching.rank_scene(candidate, evidence)
        self.assertFalse(result['conflict'])
        self.assertEqual(result['score'], .95)
        candidate['studio'] = {'name': 'Different Brand', 'aliases': ['FamilyStrokes']}
        self.assertFalse(stashdb_matching.rank_scene(candidate, evidence)['conflict'])
        candidate['studio'] = {'name': 'Family Strokes Extra'}
        self.assertTrue(stashdb_matching.rank_scene(candidate, evidence)['conflict'])

    def test_date_window_query_stops_at_upper_bound_without_sending_internal_filter(self):
        client = self.client()
        filters = stashdb_matching._date_filter('2020-01-01')
        self.assertEqual(filters['date'], {'value': '2019-12-17', 'modifier': 'GREATER_THAN'})
        with mock.patch.object(client, 'query', side_effect=[
            {'queryScenes': {'count': 10000, 'scenes': [scene(release_date='2019-12-18')]}},
            {'queryScenes': {'count': 10000, 'scenes': [scene('next', release_date='2020-01-15'), scene('outside', release_date='2020-01-16')]}},
        ]) as query:
            rows, overflow = client.scenes(filters)
        self.assertFalse(overflow)
        self.assertEqual([row['id'] for row in rows], [SCENE, 'next'])
        self.assertNotIn('_date_end', query.call_args.args[1]['input'])
        self.assertEqual(query.call_args.args[1]['input']['direction'], 'ASC')

    def test_studio_spacing_punctuation_and_aliases_share_identity_comparison(self):
        candidate = scene(studio={'id': STUDIO, 'name': 'Example Studio', 'aliases': ['Another Brand']})
        evidence = {'title': '', 'date': '2026-10-22', 'studio': '', 'actors': ['Jane Doe'], 'duration': 1200}
        client = mock.Mock()
        client.studios.return_value = [candidate['studio']]
        for name in ('ExampleStudio', 'example.studio', 'Example Studio', 'EXAMPLE-STUDIO', 'AnotherBrand'):
            with self.subTest(name=name):
                evidence['studio'] = name
                ranked = stashdb_matching.rank_scene(candidate, evidence)
                self.assertFalse(ranked['conflict'])
                self.assertIn('Studio matches', ranked['reasons'])
                self.assertEqual(stashdb_matching._studio_ids(client, name), [STUDIO])

    def test_identity_and_scene_queries_read_all_reported_pages(self):
        client = self.client()
        for method, field, collection, argument in (
            (client.studios, 'queryStudios', 'studios', 'Studio'),
            (client.performers, 'queryPerformers', 'performers', 'Actor'),
            (client.scenes, 'queryScenes', 'scenes', {'title': 'Scene'}),
        ):
            with self.subTest(field=field), mock.patch.object(client, 'query', side_effect=[
                {field: {'count': 2, collection: [{'id': 'one'}]}},
                {field: {'count': 2, collection: [{'id': 'two'}]}},
            ]) as query:
                result = method(argument)
                rows = result[0] if field == 'queryScenes' else result
                self.assertEqual([row['id'] for row in rows], ['one', 'two'])
                self.assertEqual(query.call_args.args[1]['input']['page'], 2)
                self.assertFalse(client.incomplete)
                if field == 'queryScenes':
                    self.assertFalse(result[1])

    def test_repeated_api_page_is_incomplete_and_terminates(self):
        client = self.client()
        with mock.patch.object(client, 'query', return_value={'queryStudios': {
            'count': 30, 'studios': [{'id': STUDIO, 'name': 'Studio'}]}}) as query:
            self.assertEqual(len(client.studios('Studio')), 1)
        self.assertTrue(client.incomplete)
        self.assertEqual(query.call_count, 2)

    def test_parent_folder_exact_actor_alias_strengthens_scene_match(self):
        evidence = stashdb_matching.hints({'name': 'A summer scene.mp4',
            'path': r'R:\Media\Jane Alias\A summer scene.mp4', 'duration': 1200})
        client = mock.Mock(incomplete=False)
        client.performers.return_value = [scene()['performers'][0]['performer']]
        client.scenes.return_value = ([scene()], False)
        result = stashdb_matching.search_scenes(client, evidence, minimum_confidence=64)
        self.assertIn('Jane Alias', result['hints']['actors'])
        self.assertEqual(result['automatic_match'], SCENE)
        self.assertEqual(result['candidates'][0]['score'], .65)
        self.assertIn('Actor names or aliases match', result['candidates'][0]['reasons'])
        evidence['actors'] = ['Jane Alias A summer scene']
        result = stashdb_matching.search_scenes(client, evidence, minimum_confidence=64)
        self.assertEqual(result['automatic_match'], SCENE)
        self.assertEqual(result['candidates'][0]['score'], .65)
        evidence['actors'] = []
        evidence['folder_actor'] = 'Media'
        result = stashdb_matching.search_scenes(client, evidence, minimum_confidence=64)
        self.assertEqual(result['hints']['actors'], [])
        self.assertIsNone(result['automatic_match'])

    def test_complete_date_actor_scope_does_not_run_broad_title_query(self):
        evidence = {'title': 'unrelated', 'date': '2026-10-22', 'studio': '', 'actors': ['Jane Doe'], 'duration': 1200}
        client = mock.Mock(incomplete=False)
        client.performers.return_value = [scene()['performers'][0]['performer']]
        client.scenes.side_effect = [([scene()], False), ([scene()], True)]
        result = stashdb_matching.search_scenes(client, evidence, minimum_confidence=64)
        self.assertEqual(result['automatic_match'], SCENE)
        self.assertFalse(result['truncated'])
        client.scenes.assert_called_once()

    def test_folder_actor_evidence_survives_automatic_apply_and_adds_cast(self):
        stashdb_client.save_settings(self.config, {'enabled': True, 'auto_apply': True,
            'minimum_confidence': 64, 'actor_images': False, 'scene_images': True, 'correct_cast': True})
        with self.database.write_transaction() as connection:
            connection.execute("UPDATE asset SET name='A summer scene.mp4',path=?,catalog_title=NULL,original_title=NULL,"
                "studio=NULL,release_date=NULL WHERE id=1", (r'R:\Media\Jane Alias\A summer scene.mp4',))
        with mock.patch('peach.stashdb_client.Client', return_value=self.client()):
            result = stashdb.scan_assets(self.config, self.database, [{'id': 1}],
                progress=lambda **_: None, issue=lambda *_, **__: None, force=True)
        self.assertEqual(result['applied'], 1)
        with self.database.read_connection() as connection:
            self.assertEqual(connection.execute("SELECT e.canonical_name FROM asset_entity ae JOIN entity e ON e.id=ae.entity_id "
                "WHERE ae.asset_id=1 AND e.kind='performer'").fetchone()[0], 'Jane Doe')

    def test_complete_date_studio_scope_does_not_run_broad_overflowing_fallbacks(self):
        evidence = {'title': 'unrelated', 'date': '2026-10-22', 'studio': 'Evil Angel', 'actors': ['Jane Doe'], 'duration': 1200}
        client = mock.Mock(incomplete=False)
        client.studios.return_value = [{'id': STUDIO, 'name': 'Evil Angel'}]
        client.scenes.side_effect = [([scene()], False), ([scene()], True)]
        result = stashdb_matching.search_scenes(client, evidence, minimum_confidence=64)
        self.assertEqual(result['automatic_match'], SCENE)
        self.assertFalse(result['truncated'])
        client.scenes.assert_called_once()
        client.performers.assert_not_called()

    def test_65_percent_scene_applies_at_64_percent_and_leaves_review_queue(self):
        stashdb_client.save_settings(self.config, {'enabled': True, 'auto_apply': True, 'minimum_confidence': 64, 'actor_images': False})
        self.scenes = [scene(title='zzzzzz', performers=[])]
        with self.database.write_transaction() as connection:
            connection.execute("UPDATE asset SET name='file.mp4',studio='Evil Angel',release_date='2026-10-22' WHERE id=1")
        with mock.patch('peach.stashdb_client.Client', return_value=self.client()):
            result = stashdb.scan_assets(self.config, self.database, [{'id': 1}], progress=lambda **_: None, issue=lambda *_, **__: None, force=True)
        self.assertEqual(result['applied'], 1)
        self.assertEqual(stashdb.review_queue(self.config, self.database), [])
        record = json.loads((self.config.directory('state') / 'stashdb-matches' / '1.json').read_text(encoding='utf-8'))
        self.assertEqual(record['match']['score'], .65)

    def test_threshold_accepts_65_percent_without_a_separate_strong_match_gate(self):
        evidence = {'title': '', 'date': '2026-10-22', 'studio': 'Evil Angel', 'actors': [], 'duration': 1200}
        client = mock.Mock(incomplete=False)
        client.studios.return_value = [{'id': STUDIO, 'name': 'Evil Angel'}]
        client.scenes.return_value = ([scene()], False)
        result = stashdb_matching.search_scenes(client, evidence, minimum_confidence=64)
        self.assertEqual(result['candidates'][0]['score'], .65)
        self.assertEqual(result['automatic_match'], SCENE)
        evidence['actors'] = ['Jane Alias', 'Unknown Two', 'Unknown Three']
        client.performers.return_value = []
        client.scenes.return_value = ([scene(), scene('44444444-4444-4444-8444-444444444444', performers=[])], False)
        result = stashdb_matching.search_scenes(client, evidence, minimum_confidence=64)
        self.assertEqual(result['candidates'][0]['score'], .75)
        self.assertEqual(result['automatic_match'], SCENE)
        evidence['actors'] = []
        client.scenes.return_value = ([scene(), scene('44444444-4444-4444-8444-444444444444')], False)
        result = stashdb_matching.search_scenes(client, evidence, minimum_confidence=64)
        self.assertIsNone(result['automatic_match'])
        self.assertIn('Tied scene matches require review', result['review_reasons'])

    def test_fingerprint_reads_bounded_local_file_and_uses_fingerprint_duration(self):
        from peach.stashdb_files import fingerprint_evidence
        media = self.root / 'fingerprint.mp4'
        media.write_bytes(bytes(131072))
        with self.database.write_transaction() as connection:
            connection.execute("UPDATE asset SET path=?,location='local' WHERE id=1", (str(media),))
        evidence = {'title': '', 'date': '', 'studio': '', 'actors': [], 'duration': 1200}
        fingerprint_evidence(self.database, 1, evidence, {'fingerprint_matching': False})
        self.assertNotIn('oshash', evidence)
        fingerprint_evidence(self.database, 1, evidence, {'fingerprint_matching': True})
        self.assertEqual(evidence['oshash'], '0000000000020000')
        candidate = scene(duration=900, fingerprints=[{'algorithm': 'OSHASH', 'hash': evidence['oshash'], 'duration': 1200}])
        ranked = stashdb_matching.rank_scene(candidate, evidence)
        self.assertEqual(ranked['score'], 1)
        self.assertIn('File fingerprint matches', ranked['reasons'])
        self.assertIn('Duration matches', ranked['reasons'])
        client = mock.Mock(incomplete=False)
        client.fingerprint_scenes.return_value = [candidate]
        self.assertEqual(stashdb_matching.search_scenes(client, evidence)['automatic_match'], SCENE)

    def test_review_rerun_targets_only_queued_scenes(self):
        from peach.matching_jobs import selection
        folder = self.config.directory('state') / 'stashdb-review'
        folder.mkdir(parents=True, exist_ok=True)
        (folder / '1.json').write_text(json.dumps({'candidates': [scene()]}), encoding='utf-8')
        self.assertEqual([row['id'] for row in selection(self.config, self.database, 'stashdb_review')], [1])

    def test_synced_tags_appear_in_global_index_and_peach_taste_without_jav_code(self):
        from peach.web_state import WebContract
        from peach.web_entity import q_index
        from peach.taste_history import _peach_dashboard_evidence, _tag_inventory
        from peach.taste_evidence import IdentityIndex, collection_evidence
        from collections import defaultdict, Counter
        with self.database.write_transaction() as connection:
            connection.execute("UPDATE asset SET code=NULL,snapshot_path=NULL,play_seconds=180,play_count=1 WHERE id=1")
            stashdb._write_tags(connection, 1, {'tags': [{'id': 'tag-1', 'name': 'Scene theme'}]})
            stashdb._write_tags(connection, 1, {'tags': [{'id': 'tag-1', 'name': 'Scene theme'}]})
            self.assertEqual(connection.execute("SELECT count(*) FROM asset_entity WHERE role='tag'").fetchone()[0], 1)
            upsert_asset_entity(connection, kind='tag', name='Scene theme', asset_id=1, role='tag', source='user:manual')
        contract = WebContract(self.database.db_path, database=self.database, avatar_root=self.root / 'avatars',
            candidate_root=self.root / 'candidates', cover_root=self.root / 'covers', follow_state_root=self.root / 'state')
        self.assertIn('Scene theme', {row['k'] for row in q_index(contract, 'tags')['items']})
        with self.database.read_connection() as connection:
            evidence = _peach_dashboard_evidence(connection, None)
            self.assertEqual(evidence['scores']['tag']['scene theme'], 3.75)
            self.assertEqual(evidence['items']['tag']['scene theme'], {1})
            self.assertEqual(_tag_inventory(connection)['Scene theme'], 1)
            index = IdentityIndex(connection)
            counters = {name: defaultdict(Counter) for name in ('馆藏积累', '观看与反馈')}
            collection_evidence(connection, index, counters)
            self.assertIn('Scene theme', index.names['tag'].values())
            self.assertEqual(connection.execute("SELECT count(*) FROM asset_entity WHERE role='tag'").fetchone()[0], 2)
    def test_scene_resync_fills_missing_fields_and_adds_tags_without_searching(self):
        from peach import stashdb_scene_sync
        from peach.fsutil import atomic_write_text
        stashdb_client.save_settings(self.config, {'scene_images': False, 'actor_images': False, 'correct_cast': True})
        with self.database.write_transaction() as connection:
            connection.execute("UPDATE asset SET catalog_title='Existing title',studio='Existing studio' WHERE id=1")
            upsert_asset_entity(connection, kind='performer', name='Existing Actor', asset_id=1, role='performer', source='scan:filename-actors')
            connection.execute("INSERT INTO asset_tag(asset_id,tag,source,confidence) VALUES(1,'Existing tag','user:manual',1)")
        atomic_write_text(self.config.directory('state') / 'stashdb-matches/1.json', json.dumps({'scene_id': SCENE, 'reviewed': True}))
        self.scenes[0]['tags'] = [{'id': 'tag-one', 'name': 'New tag'}, {'id': 'tag-two', 'name': 'Existing tag'}]
        client = self.client()
        with mock.patch('peach.stashdb_client.Client', return_value=client):
            result = stashdb_scene_sync.run(self.config, self.database, progress=lambda **kw: None, issue=mock.Mock(), active=lambda: True)
        self.assertEqual(result['stashdb_applied'], 1)
        self.assertTrue(all('findScene' in json.loads(call.body)['query'] for call in self.calls))
        with self.database.read_connection() as connection:
            row = connection.execute('SELECT catalog_title,studio,release_date FROM asset WHERE id=1').fetchone()
            self.assertEqual(tuple(row), ('Existing title', 'Existing studio', '2026-10-22'))
            self.assertEqual({row[0] for row in connection.execute('SELECT tag FROM asset_tag WHERE asset_id=1')}, {'New tag', 'Existing tag'})
            self.assertEqual(connection.execute("SELECT source FROM asset_tag WHERE tag='Existing tag'").fetchone()[0], 'user:manual')
            self.assertEqual(connection.execute("SELECT canonical_name FROM entity WHERE kind='performer'").fetchone()[0], 'Existing Actor')
    def scene_contract(self):
        return SimpleNamespace(database=self.database, read_connection=self.database.read_connection,
            write_transaction=self.database.write_transaction, cover_root=self.root / 'covers', cache_bust=mock.Mock())

    def test_scene_edit_saves_fields_and_cast_with_manual_protection(self):
        from peach import web_scene_metadata, filename_actors
        from peach.field_owners import owner_of, RevisionConflict
        contract = self.scene_contract()
        with mock.patch('peach.web_scene_metadata.q_item', return_value={'id': 1}):
            web_scene_metadata.w_scene_metadata(contract, {'id': 1, 'expected_revision': 0,
                'values': {'catalog_title': 'Manual title', 'release_date': '2026-10-22', 'studio': 'Manual studio'},
                'performers': ['Clara Fargo', 'Jane Doe']})
        saved = web_scene_metadata.q_scene_metadata(contract, {'id': '1'})
        self.assertEqual(saved['catalog_title'], 'Manual title')
        self.assertEqual(saved['performers'], ['Clara Fargo', 'Jane Doe'])
        with self.database.write_transaction() as connection:
            row = connection.execute('SELECT field_owners FROM asset WHERE id=1').fetchone()
            self.assertEqual(owner_of(row[0], 'performers'), 'user:manual')
            self.assertFalse(stashdb._write_cast(connection, 1, scene(), True, stashdb.SOURCE, False))
            self.assertEqual(filename_actors.apply(connection, [1], actors=True), 0)
        with self.assertRaises(RevisionConflict), mock.patch('peach.web_scene_metadata.q_item', return_value={}):
            web_scene_metadata.w_scene_metadata(contract, {'id': 1, 'expected_revision': 0, 'values': {'catalog_title': 'Stale'}})

    def test_empty_manual_cast_stays_empty_during_automatic_matching(self):
        from peach import web_scene_metadata, filename_actors
        contract = self.scene_contract()
        with mock.patch('peach.web_scene_metadata.q_item', return_value={}):
            web_scene_metadata.w_scene_metadata(contract, {'id': 1, 'expected_revision': 0, 'values': {}, 'performers': []})
        with self.database.write_transaction() as connection:
            self.assertFalse(stashdb._write_cast(connection, 1, scene(), True, stashdb.SOURCE, True))
            filename_actors.apply(connection, [1])
        self.assertEqual(web_scene_metadata.q_scene_metadata(contract, {'id': 1})['performers'], [])

    def test_scene_pictures_are_scoped_to_asset_and_validate_before_writing(self):
        import base64
        from peach import web_scene_metadata
        contract = self.scene_contract()
        image = io.BytesIO()
        Image.new('RGB', (640, 360), 'blue').save(image, 'JPEG')
        encoded = base64.b64encode(image.getvalue()).decode()
        detector = SimpleNamespace(detect=lambda image: [])
        with mock.patch('peach.web_scene_metadata.q_item', return_value={}), mock.patch('peach.cover_artwork._default_detector', return_value=detector):
            web_scene_metadata.w_scene_metadata(contract, {'id': 1, 'expected_revision': 0, 'values': {}, 'cover': encoded, 'thumbnail': encoded})
        self.assertTrue((contract.cover_root / 'MANUAL-ASSET-1.jpg').is_file())
        self.assertTrue((contract.cover_root / 'MANUAL-THUMB-1.jpg').is_file())
        from peach.web_state import WebContract
        from peach.web_catalog import attach_artwork_fields
        web = WebContract(self.database.db_path, cover_root=contract.cover_root, database=self.database)
        selected, sibling = {'id': 1, 'code': 'ABW-001'}, {'id': 2, 'code': 'ABW-001'}
        attach_artwork_fields(web, selected)
        attach_artwork_fields(web, sibling)
        self.assertEqual(selected['cover_key'], 'MANUAL-ASSET-1')
        self.assertEqual(selected['thumbnail_key'], 'MANUAL-THUMB-1')
        self.assertFalse(sibling['has_cover'])
        saved = web_scene_metadata.q_scene_metadata(contract, {'id': 1})
        self.assertGreater(saved['mutation_revision'], 0)
        with self.assertRaises(ValueError):
            web_scene_metadata.w_scene_metadata(contract, {'id': 1, 'expected_revision': saved['mutation_revision'], 'values': {'catalog_title': 'Invalid picture'}, 'cover': 'not base64'})
        self.assertNotEqual(web_scene_metadata.q_scene_metadata(contract, {'id': 1})['catalog_title'], 'Invalid picture')

    def test_single_scene_rematch_starts_only_selected_metadata_job(self):
        from peach import web_scene_metadata
        with mock.patch('peach.web_library_processing.w_library_processing', return_value={'requested_stage': 'rematch'}) as start:
            result = web_scene_metadata.w_rematch_metadata(self.scene_contract(), {'id': 1, 'kind': 'scene'})
        self.assertEqual(start.call_args.args[1], {'stage': 'rematch', 'asset_ids': [1]})
        self.assertEqual(result['requested_stage'], 'rematch')

    def test_single_entity_rematch_uses_only_requested_identity(self):
        from peach import web_scene_metadata
        with self.database.write_transaction() as connection:
            entity_id = upsert_asset_entity(connection, kind='studio', name='Example Studio', asset_id=1, role='studio', source='test')
        with mock.patch('peach.settings_file.active', return_value=self.config), mock.patch('peach.stashdb_client.Client') as client, mock.patch('peach.stashdb_entities._match', return_value={'id': STUDIO}) as match, mock.patch('peach.stashdb_entities._apply') as apply:
            self.assertTrue(web_scene_metadata.w_rematch_metadata(self.scene_contract(), {'id': entity_id, 'kind': 'studio'})['ok'])
        self.assertEqual(match.call_args.args[1]['id'], entity_id)
        self.assertEqual(apply.call_args.args[3]['kind'], 'studio')
        client.return_value.scenes.assert_not_called()
        client.return_value.close.assert_called_once()

    def test_actor_details_aliases_manual_override_and_birthday(self):
        from datetime import date
        from peach import actor_details
        with self.database.write_transaction() as connection:
            entity_id = upsert_asset_entity(connection, kind='performer', name='Jane Doe', asset_id=1,
                role='performer', source='test')
            actor_details.sync(connection, entity_id, {'birth_date': '1996-01-12', 'height': 170,
                'aliases': ['Chloe', 'Clara Fargo', 'Larissa'], 'country': 'US', 'breast_type': 'NATURAL'})
            self.assertEqual(actor_details.public(connection, entity_id, date(2026, 1, 11))['age'], 29)
            self.assertEqual(actor_details.public(connection, entity_id, date(2026, 1, 12))['age'], 30)
            self.assertIn('Clara Fargo', [row[0] for row in connection.execute('SELECT alias FROM entity_alias WHERE entity_id=?', (entity_id,))])
        contract = SimpleNamespace(database=self.database, cache_bust=mock.Mock())
        actor_details.write(contract, {'entity_id': entity_id, 'values': {'height': '172'}})
        with self.database.write_transaction() as connection:
            actor_details.sync(connection, entity_id, {'height': 168, 'aliases': ['New Alias']})
            self.assertEqual(actor_details.public(connection, entity_id)['height'], '172')
        actor_details.write(contract, {'entity_id': entity_id, 'values': {'height': None}})
        with self.database.read_connection() as connection:
            self.assertEqual(actor_details.public(connection, entity_id)['height'], 168)
        for values in ({'birth_date': '2020-02-31'}, {'height': '999'}, {'age': '30'},
                       {'career_start_year': '2020', 'career_end_year': '2010'}):
            with self.assertRaises(ValueError):
                actor_details.write(contract, {'entity_id': entity_id, 'values': values})

    def test_actor_url_binding_and_synced_links(self):
        from peach import actor_details, stashdb_entities
        with self.database.write_transaction() as connection:
            eid = upsert_asset_entity(connection, kind='performer', name='Local Actor', asset_id=1, role='performer', source='test')
        contract = SimpleNamespace(database=self.database, cache_bust=mock.Mock())
        url = f'https://stashdb.org/performers/{ACTOR}'
        actor_details.write(contract, {'entity_id': eid, 'values': {'stashdb_url': url}})
        client = mock.Mock(incomplete=False)
        client.performer.return_value = {'id': ACTOR, 'name': 'Remote Actor'}
        self.assertEqual(stashdb_entities._match(client, {'remote': [ACTOR], 'kind': 'performer'})['id'], ACTOR)
        client.performers.assert_not_called()
        with self.database.write_transaction() as connection:
            actor_details.sync(connection, eid, {'id': ACTOR, 'urls': [
                {'url': 'https://example.com/actor', 'site': {'name': 'Official'}},
                {'url': 'https://example.com/actor'}, {'url': 'javascript:alert(1)'}]})
            details = actor_details.public(connection, eid)
        self.assertEqual(details['stashdb_url'], url)
        self.assertEqual(details['stashdb_links'], [{'url': 'https://example.com/actor', 'label': 'Official'}])
        for invalid in ('https://example.com/performers/' + ACTOR, 'https://stashdb.org/scenes/' + ACTOR):
            with self.assertRaises(ValueError):
                actor_details.write(contract, {'entity_id': eid, 'values': {'stashdb_url': invalid}})
        actor_details.write(contract, {'entity_id': eid, 'values': {'stashdb_url': ''}})
        with self.database.read_connection() as connection:
            self.assertEqual(actor_details.public(connection, eid)['stashdb_links'], [])

    def test_actor_url_save_does_not_validate_untouched_source_career(self):
        from peach import actor_details, web_scene_metadata
        with self.database.write_transaction() as connection:
            eid = upsert_asset_entity(connection, kind='performer', name='Local Name', asset_id=1, role='performer', source='test')
            connection.execute('UPDATE entity SET metadata_json=? WHERE id=?', (json.dumps({
                'stashdb_profile': {'career_start_year': 2020, 'career_end_year': 2010}}), eid))
        contract = self.scene_contract()
        url = f'https://stashdb.org/performers/{ACTOR}'
        saved = actor_details.write(contract, {'entity_id': eid, 'values': {'stashdb_url': url}})
        self.assertEqual(saved['actor_details']['stashdb_url'], url)
        with mock.patch('peach.settings_file.active', return_value=self.config), mock.patch('peach.stashdb_client.Client') as client, mock.patch('peach.stashdb_entities._apply'):
            client.return_value.incomplete = False
            client.return_value.performer.return_value = {'id': ACTOR, 'name': 'Different Source Name'}
            self.assertTrue(web_scene_metadata.w_rematch_metadata(contract, {'kind': 'performer', 'id': eid})['ok'])
            client.return_value.performer.assert_called_once_with(ACTOR)
            client.return_value.performers.assert_not_called()
        with self.database.write_transaction() as connection:
            other = upsert_asset_entity(connection, kind='performer', name='Duplicate Actor', asset_id=1, role='performer', source='test')
        with self.assertRaisesRegex(actor_details.ActorDetailsError, 'Local Name'):
            actor_details.write(contract, {'entity_id': other, 'values': {'stashdb_url': url}})
        with self.database.read_connection() as connection:
            self.assertEqual(actor_details.public(connection, eid)['stashdb_url'], url)

    def test_entity_resync_only_requests_existing_identity_kind(self):
        from peach import stashdb_entities, actor_details
        with self.database.write_transaction() as connection:
            actor_id = upsert_asset_entity(connection, kind='performer', name='Jane Doe', asset_id=1, role='performer', source='test')
            upsert_asset_entity(connection, kind='studio', name='Evil Angel', asset_id=1, role='studio', source='test')
        client = mock.Mock()
        client.incomplete = False
        client.performers.return_value = [{'id': ACTOR, 'name': 'Jane Doe', 'aliases': ['Clara Fargo'], 'birth_date': '1996-01-12'}]
        client.studios.return_value = [{'id': STUDIO, 'name': 'Evil Angel'}]
        with mock.patch.object(stashdb_client, 'Client', return_value=client):
            self.assertEqual(stashdb_entities.resync(self.config, self.database, 'performer', progress=lambda **kw: None,
                issue=lambda *args: None, active=lambda: True), 1)
            client.studios.assert_not_called()
            client.scenes.assert_not_called()
            client.scene.assert_not_called()
            client.performer.return_value = {'id': ACTOR, 'name': 'Jane Doe', 'aliases': ['Clara Fargo'], 'height': 170, 'gender': 'FEMALE'}
            stashdb_entities.resync(self.config, self.database, 'performer', progress=lambda **kw: None,
                issue=lambda *args: None, active=lambda: True)
            client.performer.assert_called_once_with(ACTOR)
            client.reset_mock()
            progress = mock.Mock()
            stashdb_entities.resync(self.config, self.database, 'performer', progress=progress,
                issue=lambda *args: None, active=lambda: True, completed=[actor_id])
            client.performer.assert_not_called()
            self.assertEqual(progress.call_args.kwargs, {'checked': 1, 'total': 1})
            stashdb_entities.resync(self.config, self.database, 'studio', progress=lambda **kw: None,
                issue=lambda *args: None, active=lambda: True)
            client.performers.assert_not_called()
            client.scenes.assert_not_called()
        with self.database.read_connection() as connection:
            self.assertEqual(actor_details.public(connection, actor_id)['height'], 170)
            self.assertEqual(actor_details.public(connection, actor_id)['gender'], 'FEMALE')

    def test_resync_task_bypasses_media_and_scene_processing(self):
        from peach import library_processing
        with mock.patch('peach.stashdb_entities.resync', return_value=2) as resync, \
             mock.patch.object(library_processing, '_scan_sources') as scan, \
             mock.patch.object(library_processing, '_collection_rows') as collect:
            result = library_processing.process_library(self.config, self.database.db_path,
                self.root / 'candidates', self.root / 'covers', database=self.database, stage='stashdb_actors')
        self.assertEqual(result['status'], 'complete')
        self.assertEqual(result['stashdb_applied'], 2)
        self.assertEqual(resync.call_args.args[2], 'performer')
        scan.assert_not_called()
        collect.assert_not_called()

    def test_ignored_filename_stages_bypass_discovery_and_other_metadata_providers(self):
        from peach import filename_matching, library_processing
        filename_matching.save(self.config.directory('state'), {'actors': True, 'studios': True, 'ignore_terms': '!'})
        stashdb_client.save_settings(self.config, {'enabled': True, 'ignore_terms': '!'})
        with self.database.write_transaction() as connection:
            connection.execute("UPDATE asset SET path='R:\\scene!.mp4',name='Evil!Angel.26.10.22.Jane.Doe.mp4' WHERE id=1")
        for stage in ('filename_ignored', 'stashdb_ignored'):
            with self.subTest(stage=stage), \
                    mock.patch.object(library_processing, '_scan_sources') as scan, \
                    mock.patch.object(library_processing, '_collection_rows') as collect, \
                    mock.patch('peach.stashdb.scan_assets', return_value={'applied': 1, 'review': 0}) as remote:
                result = library_processing.process_library(self.config, self.database.db_path,
                    self.root / 'candidates', self.root / 'covers', database=self.database, stage=stage)
                self.assertEqual(result['status'], 'complete')
                scan.assert_not_called()
                collect.assert_not_called()
                if stage == 'stashdb_ignored':
                    self.assertEqual([row['id'] for row in remote.call_args.args[2]], [1])
                    self.assertTrue(remote.call_args.kwargs['force'])
                else:
                    remote.assert_not_called()

    def test_rematch_start_snapshots_matching_ids_and_rejects_an_active_task(self):
        from dataclasses import replace
        from peach import filename_matching, web_library_processing
        config = replace(self.config, present=True, data_root_found=True, locations={'local': (r'R:\media',)})
        filename_matching.save(config.directory('state'), {'actors': True, 'studios': True, 'ignore_terms': '!'})
        with self.database.write_transaction() as connection:
            connection.execute("UPDATE asset SET path='R:\\media\\scene!.mp4' WHERE id=1")
            connection.execute("INSERT INTO asset(id,location,path,name,medium) VALUES(2,'local','R:\\media\\ordinary.mp4','ordinary.mp4','video')")
        job = mock.Mock()
        job.snapshot.return_value = {}
        job.start.return_value = {'requested_stage': 'filename_ignored'}
        contract = SimpleNamespace(database=self.database, db_path=self.database.db_path, library_processing_job=job)
        with mock.patch('peach.settings_file.active', return_value=config):
            web_library_processing.w_library_processing(contract, {'stage': 'filename_ignored'})
            self.assertEqual(job.start.call_args.kwargs['recovery']['asset_ids'], [1])
            job.snapshot.return_value = {'status': 'running', 'requested_stage': 'filename_ignored'}
            with self.assertRaisesRegex(ValueError, 'A scan is already running'):
                web_library_processing.w_library_processing(contract, {'stage': 'filename_ignored'})

    def test_pending_review_request_starts_with_selected_scope_and_estimate(self):
        from dataclasses import replace
        from peach import web_library_processing
        config = replace(self.config, present=True, data_root_found=True, locations={'local': (r'R:\media',)})
        job = mock.Mock()
        job.snapshot.return_value = {}
        job.start.return_value = {'requested_stage': 'stashdb_review'}
        contract = SimpleNamespace(database=self.database, db_path=self.database.db_path, library_processing_job=job)
        with mock.patch('peach.settings_file.active', return_value=config):
            result = web_library_processing.w_library_processing(contract, {'stage': 'stashdb_review', 'asset_ids': [1]})
        self.assertEqual(result['requested_stage'], 'stashdb_review')
        self.assertEqual(job.start.call_args.kwargs['initial']['estimate_file_count'], 1)
        self.assertEqual(job.start.call_args.kwargs['recovery']['asset_ids'], [1])

    def test_pending_review_rerun_snapshots_the_entire_queue_beyond_display_limit(self):
        from dataclasses import replace
        from peach import web_library_processing
        config = replace(self.config, present=True, data_root_found=True, locations={'local': (r'R:\media',)})
        folder = config.directory('state') / 'stashdb-review'
        folder.mkdir(parents=True, exist_ok=True)
        with self.database.write_transaction() as connection:
            for identity in range(2, 451):
                connection.execute("INSERT INTO asset(id,location,path,name,medium) VALUES(?,'local',?,?,'video')",
                    (identity, f'R:\\media\\{identity}.mp4', f'{identity}.mp4'))
        for identity in range(1, 451):
            (folder / f'{identity}.json').write_text(json.dumps({'candidates': [scene(score=.9)] if identity <= 250 else []}), encoding='utf-8')
        self.assertEqual(len(stashdb.review_queue(config, self.database)), 200)
        self.assertEqual(len(stashdb.review_queue(config, self.database, limit=None)), 250)
        job = mock.Mock()
        job.snapshot.return_value = {}
        contract = SimpleNamespace(database=self.database, db_path=self.database.db_path, library_processing_job=job)
        with mock.patch('peach.settings_file.active', return_value=config):
            web_library_processing.w_library_processing(contract, {'stage': 'stashdb_review'})
        self.assertEqual(job.start.call_args.kwargs['initial']['estimate_file_count'], 250)
        self.assertEqual(job.start.call_args.kwargs['recovery']['asset_ids'], list(range(1, 251)))
        with mock.patch('peach.settings_file.active', return_value=config):
            web_library_processing.w_library_processing(contract, {'stage': 'stashdb_quick', 'quick_threshold': 64})
            self.assertEqual(job.start.call_args.kwargs['recovery']['asset_ids'], list(range(1, 251)))
            with self.assertRaisesRegex(ValueError, 'No saved StashDB matches'):
                web_library_processing.w_library_processing(contract, {'stage': 'stashdb_quick', 'quick_threshold': 100})

    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        self.config = PeachConfig(data_root=self.root, path=self.root / 'config.toml')
        self.database = LedgerDatabase(self.root / 'database' / 'ledger.db')
        self.database.db_path.parent.mkdir()
        upgrade(self.database.db_path, Path(__file__).resolve().parents[1] / 'migrations')
        with self.database.write_transaction() as connection:
            connection.execute("INSERT INTO asset(id,location,path,name,medium,duration) VALUES(1,'local','R:\\scene.mp4',?, 'video',1200)",
                ('EvilAngel.26.10.22.Jane.Doe.mp4',))
        stashdb_client.save_settings(self.config, {'api_key': 'test-secret-token'})
        self.calls = []
        self.scenes = [scene()]

    def transport(self, request, _timeout, _limit):
        self.calls.append(request)
        if request.method == 'GET':
            return HttpResponse(200, {}, b'image', request.url)
        payload = json.loads(request.body or '{}')
        query = payload.get('query', '')
        if 'queryPerformers' in query:
            data = {'queryPerformers': {'count': 1, 'performers': [scene()['performers'][0]['performer']]}}
        elif 'queryStudios' in query:
            data = {'queryStudios': {'studios': [scene()['studio']]}}
        elif 'queryScenes' in query:
            data = {'queryScenes': {'count': len(self.scenes), 'scenes': self.scenes}}
        elif 'findScene' in query:
            data = {'findScene': self.scenes[0]}
        elif 'findPerformer' in query:
            data = {'findPerformer': self.scenes[0]['performers'][0]['performer']}
        else:
            data = {'me': {'id': 'test-account', 'name': 'Test account'}}
        return HttpResponse(200, {}, json.dumps({'data': data}).encode(), stashdb_client.ENDPOINT)

    def client(self):
        client = stashdb_client.Client(self.config, transport=self.transport, interval=0)
        self.addCleanup(client.close)
        return client

    def test_actor_and_studio_mode_never_queries_scenes_and_reuses_shared_identities(self):
        stashdb_client.save_settings(self.config, {'enabled': True, 'scene_images': False,
            'actor_images': False, 'correct_cast': True})
        with self.database.write_transaction() as connection:
            for kind, name in [('performer', 'Jane Doe'), ('studio', 'Evil Angel')]:
                upsert_asset_entity(connection, kind=kind, name=name, asset_id=1, role=kind,
                    source='scan:filename-actors')
        issues = []
        with mock.patch('peach.stashdb_client.Client', return_value=self.client()):
            result = stashdb.scan_assets(self.config, self.database, [{'id': 1}] * 20,
                progress=lambda **_: None, issue=lambda *args, **kwargs: issues.append(args))
        self.assertEqual(result['applied'], 2)
        self.assertEqual(issues, [])
        queries = [json.loads(call.body)['query'] for call in self.calls]
        self.assertEqual(len(queries), 2)
        self.assertFalse(any('Scene' in query for query in queries))
        self.calls.clear()
        with mock.patch('peach.stashdb_client.Client', return_value=self.client()):
            result = stashdb.scan_assets(self.config, self.database, [{'id': 1}],
                progress=lambda **_: None, issue=lambda *_, **__: None)
        self.assertEqual(result['skipped'], 2)
        self.assertEqual(self.calls, [])

    def test_actor_only_mode_installs_actor_photo_without_scene_queries(self):
        stashdb_client.save_settings(self.config, {'enabled': True, 'scene_images': False})
        with self.database.write_transaction() as connection:
            upsert_asset_entity(connection, kind='performer', name='Jane Doe', asset_id=1,
                role='performer', source='scan:filename-actors')
        image = io.BytesIO()
        Image.new('RGB', (500, 800), 'gray').save(image, format='JPEG')
        client = self.client()
        client.image = mock.Mock(return_value=image.getvalue())
        with mock.patch('peach.stashdb_client.Client', return_value=client):
            result = stashdb.scan_assets(self.config, self.database, [{'id': 1}],
                progress=lambda **_: None, issue=lambda *_, **__: None)
        self.assertEqual(result['applied'], 1)
        self.assertEqual(client.image.call_count, 1)
        self.assertEqual(len(list((self.root / 'generated/avatars').glob('performer-*.img'))), 1)
        self.assertFalse(any('Scene' in json.loads(call.body)['query'] for call in self.calls))
        self.calls.clear()
        with mock.patch('peach.stashdb_client.Client', return_value=self.client()):
            result = stashdb.scan_assets(self.config, self.database, [{'id': 1}],
                progress=lambda **_: None, issue=lambda *_, **__: None)
        self.assertEqual(result['skipped'], 1)
        self.assertEqual(self.calls, [])

    def test_synced_aliases_keep_an_actor_without_remote_images_cached(self):
        stashdb_client.save_settings(self.config, {'enabled': True, 'scene_images': False})
        with self.database.write_transaction() as connection:
            upsert_asset_entity(connection, kind='performer', name='Jane Doe', asset_id=1, role='performer', source='test')
        self.scenes[0]['performers'][0]['performer']['images'] = []
        client = self.client()
        client.performers = mock.Mock(return_value=[self.scenes[0]['performers'][0]['performer']])
        for index in range(2):
            with mock.patch('peach.stashdb_client.Client', return_value=client):
                result = stashdb.scan_assets(self.config, self.database, [{'id': 1}],
                    progress=lambda **_: None, issue=lambda *_, **__: None)
            self.assertEqual(result['applied' if index == 0 else 'skipped'], 1)
            if index == 0:
                self.calls.clear()
            else:
                self.assertEqual(self.calls, [])
        self.assertEqual(client.performers.call_count, 1)

    def test_stopping_after_stashdb_response_prevents_further_requests(self):
        from peach.processing_control import control_for
        control = control_for(self.config)
        client = self.client()
        original = client.transport
        def stop_after_response(*args):
            response = original(*args)
            control.request('stop', 'cancel-test')
            return response
        client.transport = stop_after_response
        with control.bind('cancel-test', publish=lambda **_: None, active=lambda: True,
                          db_path=self.database.db_path, mode='high'):
            with self.assertRaises(InterruptedError):
                stashdb.preview(self.config, self.database, {'asset_id': 1}, client=client)
        self.assertEqual(len(self.calls), 1)

    def test_actor_only_failures_retry_unless_failed_search_skipping_is_enabled(self):
        stashdb_client.save_settings(self.config, {'enabled': True, 'scene_images': False})
        with self.database.write_transaction() as connection:
            upsert_asset_entity(connection, kind='performer', name='Jane Doe', asset_id=1,
                role='performer', source='scan:filename-actors')
        client = self.client()
        client.performers = mock.Mock(side_effect=ValueError('temporary failure'))
        def scan():
            with mock.patch('peach.stashdb_client.Client', return_value=client):
                return stashdb.scan_assets(self.config, self.database, [{'id': 1}],
                    progress=lambda **_: None, issue=lambda *_, **__: None)
        scan()
        scan()
        self.assertEqual(client.performers.call_count, 2)
        stashdb_client.save_settings(self.config, {'skip_failed': True})
        self.assertEqual(scan()['skipped'], 1)
        self.assertEqual(client.performers.call_count, 2)
        with self.database.write_transaction() as connection:
            connection.execute("UPDATE entity SET canonical_name='Jane Alias' WHERE kind='performer'")
        self.assertEqual(scan()['skipped'], 0)
        self.assertEqual(client.performers.call_count, 3)

    def test_structured_queries_match_date_studio_and_cast_without_scene_title(self):
        result = stashdb.preview(self.config, self.database, {'asset_id': 1}, client=self.client())
        self.assertEqual(result['automatic_match'], SCENE)
        self.assertEqual(result['hints']['title'], '')
        self.assertEqual(result['hints']['actors'], ['Jane Doe'])
        queries = [json.loads(call.body)['variables'].get('input', {}) for call in self.calls]
        self.assertTrue(any(query.get('date', {}).get('value') == '2026-10-07' and 'studios' in query for query in queries))
        self.assertIn('Actor names or aliases match', result['candidates'][0]['reasons'])
        self.assertTrue(all(call.headers['ApiKey'] == 'test-secret-token' for call in self.calls))
        self.assertTrue(all(call.url == stashdb_client.ENDPOINT for call in self.calls))

    def test_ties_conflicting_dates_and_deleted_records_need_review(self):
        self.scenes = [scene(), scene('44444444-4444-4444-8444-444444444444')]
        result = stashdb.preview(self.config, self.database, {'asset_id': 1}, client=self.client())
        self.assertIsNone(result['automatic_match'])
        self.scenes = [scene(release_date='2026-10-06'), scene('55555555-5555-4555-8555-555555555555', deleted=True)]
        result = stashdb.preview(self.config, self.database, {'asset_id': 1}, client=self.client())
        self.assertIsNone(result['automatic_match'])
        self.assertEqual(len(result['candidates']), 1)
        self.assertIn('Release date differs', result['candidates'][0]['reasons'])

    def test_settings_do_not_return_keys_and_cooldown_stops_further_requests(self):
        public = stashdb_client.settings(self.config)
        self.assertNotIn('api_key', public)
        self.assertNotIn('test-secret-token', json.dumps(public))
        requests = []
        def rate_limited(request, _timeout, _limit):
            requests.append(request)
            return HttpResponse(429, {'retry-after': '90'}, b'')
        client = stashdb_client.Client(self.config, transport=rate_limited, interval=0)
        for _ in range(2):
            with self.assertRaises(stashdb_client.RateLimited):
                client.check()
        self.assertEqual(len(requests), 1)
        with self.assertRaises(ValueError):
            client.query('mutation { sceneDestroy }')
        with self.assertRaises(ValueError):
            stashdb_client.save_settings(self.config, {'enabled': 'yes'})
        stashdb_client.save_settings(self.config, {'api_key': '', 'enabled': False})
        self.assertFalse(stashdb_client.settings(self.config)['api_key_set'])

    def test_cast_correction_preserves_manual_links_and_protected_metadata(self):
        stashdb_client.save_settings(self.config, {'correct_cast': True, 'actor_images': False, 'scene_images': False})
        with self.database.write_transaction() as connection:
            for name, source in [('Manual Actor', 'user:test'), ('Filename Guess', 'scan:filename-actors')]:
                upsert_asset_entity(connection, kind='performer', name=name, asset_id=1, role='performer', source=source)
            connection.execute("UPDATE asset SET catalog_title='Manual title',field_owners=? WHERE id=1", ('{"catalog_title":"user:manual"}',))
            token = stashdb.asset_evidence(connection, 1)[2]
        result = stashdb.apply_scene(self.config, self.database, 1, SCENE, token, client=self.client())
        self.assertTrue(result['cast_updated'])
        with self.database.read_connection() as connection:
            cast = {row[0] for row in connection.execute("SELECT e.canonical_name FROM entity e JOIN asset_entity ae ON e.id=ae.entity_id WHERE ae.asset_id=1 AND e.kind='performer'")}
            self.assertEqual(cast, {'Manual Actor', 'Jane Doe'})
            self.assertEqual(connection.execute('SELECT catalog_title FROM asset WHERE id=1').fetchone()[0], 'Manual title')
            self.assertEqual(connection.execute("SELECT external_id FROM entity_external_ref WHERE provider='stashdb' AND external_kind='performer'").fetchone()[0], ACTOR)
            self.assertEqual(connection.execute("SELECT COUNT(*) FROM asset_entity WHERE role='studio'").fetchone()[0], 1)

    def test_stale_preview_is_rejected_and_ambiguous_cast_is_not_replaced(self):
        with self.database.read_connection() as connection:
            token = stashdb.asset_evidence(connection, 1)[2]
        with self.database.write_transaction() as connection:
            connection.execute("UPDATE asset SET name='changed.mp4' WHERE id=1")
        with self.assertRaisesRegex(ValueError, 'changed'):
            stashdb.apply_scene(self.config, self.database, 1, SCENE, token, client=self.client())
        stashdb_client.save_settings(self.config, {'correct_cast': True, 'actor_images': False, 'scene_images': False})
        self.scenes[0]['performers'][0]['performer']['disambiguation'] = 'Ambiguous performer'
        with self.database.read_connection() as connection:
            token = stashdb.asset_evidence(connection, 1)[2]
        result = stashdb.apply_scene(self.config, self.database, 1, SCENE, token, client=self.client())
        self.assertFalse(result['cast_updated'])

    def test_image_options_are_independent_and_use_matching_existing_actors(self):
        with self.database.write_transaction() as connection:
            actor = upsert_asset_entity(connection, kind='performer', name='Jane Doe', asset_id=1, role='performer', source='user:test')
            token = stashdb.asset_evidence(connection, 1)[2]
        client = self.client()
        def image(url):
            output = io.BytesIO()
            Image.new('RGB', (500, 800) if 'actor' in url else (800, 450), 'gray').save(output, format='JPEG')
            return output.getvalue()
        client.image = mock.Mock(side_effect=image)
        with mock.patch('peach.cover_artwork._default_detector', return_value=SimpleNamespace(detect=lambda *_: [])):
            result = stashdb.apply_scene(self.config, self.database, 1, SCENE, token, client=client)
        self.assertTrue(result['scene_picture'])
        self.assertEqual(result['actor_photos'], 1)
        self.assertFalse(result['cast_updated'])
        self.assertTrue((self.root / 'generated/avatars' / f'performer-{actor}.img').is_file())
        self.assertTrue((self.root / 'generated/covers' / 'ASSET-ID-1.jpg').is_file())
        self.assertEqual(artwork_cast_size(self.root / 'generated/covers' / 'ASSET-ID-1.jpg', 0), 1)
        self.assertTrue(all(not call.headers.get('ApiKey') for call in self.calls if call.method == 'GET'))

    def test_actor_search_and_review_bind_the_selected_identity(self):
        with self.database.write_transaction() as connection:
            actor = upsert_asset_entity(connection, kind='performer', name='Jane Doe', asset_id=1, role='performer', source='user:test')
        result = stashdb.preview(self.config, self.database, {'performer_id': actor}, client=self.client())
        self.assertEqual(result['candidates'][0]['id'], ACTOR)
        stashdb_client.save_settings(self.config, {'actor_images': False})
        self.assertTrue(stashdb.apply_performer(self.config, self.database, actor, ACTOR, client=self.client())['ok'])
        with self.assertRaisesRegex(ValueError, 'identity'):
            stashdb.apply_performer(self.config, self.database, actor, '44444444-4444-4444-8444-444444444444', client=self.client())

    def test_disabled_scan_is_offline_and_enabled_scan_can_queue_review(self):
        row = {'id': 1}
        with mock.patch('peach.stashdb_client.Client') as factory:
            self.assertEqual(stashdb.scan_assets(self.config, self.database, [row], progress=lambda **_: None, issue=lambda *_: None), {'applied': 0, 'review': 0})
            factory.assert_not_called()
        stashdb_client.save_settings(self.config, {'enabled': True})
        client = self.client()
        with mock.patch('peach.stashdb_client.Client', return_value=client):
            result = stashdb.scan_assets(self.config, self.database, [row], progress=lambda **_: None, issue=lambda *_: None)
        self.assertEqual(result, {'applied': 0, 'review': 1, 'skipped': 0})
        self.assertTrue((self.root / 'state' / 'stashdb-review' / '1.json').is_file())
        queued = stashdb.review_queue(self.config, self.database)
        self.assertEqual(queued[0]['id'], 1)
        self.assertEqual(queued[0]['preview']['automatic_match'], SCENE)

    def test_unrelated_title_alone_never_becomes_automatic(self):
        evidence = {'title': 'A summer scene', 'date': '', 'studio': '', 'actors': [], 'duration': 0}
        ranked = stashdb_matching.rank_scene(scene(), evidence)
        self.assertFalse(ranked['strong'])
        self.assertLess(ranked['score'], .85)
        duplicate = copy.deepcopy(scene())
        duplicate['studio']['name'] = 'Other Studio'
        evidence.update(studio='EvilAngel', date='2026-10-22', actors=['Jane Alias'])
        self.assertFalse(stashdb_matching.rank_scene(duplicate, evidence)['strong'])

    def test_image_downloads_never_receive_api_keys_or_follow_redirects(self):
        client = self.client()
        with mock.patch('peach.stashdb_client.resolves_publicly', return_value=True):
            client.image('https://images.example.org/photo.jpg')
        self.assertEqual(self.calls[-1].method, 'GET')
        self.assertNotIn('ApiKey', self.calls[-1].headers)
        with self.assertRaises(ValueError):
            client.image('http://127.0.0.1/private')
        client.transport = lambda *_: HttpResponse(302, {'location': 'http://127.0.0.1/private'}, b'')
        with mock.patch('peach.stashdb_client.resolves_publicly', return_value=True), self.assertRaises(ValueError):
            client.image('https://images.example.org/photo.jpg')

    def test_library_search_escapes_literal_wildcards_and_lists_scenes(self):
        with self.database.write_transaction() as connection:
            actor = upsert_asset_entity(connection, kind='performer', name='A_100%!', asset_id=1, role='performer', source='user:test')
        self.assertEqual(stashdb.library(self.database, '100%', 'actor'), [{'id': actor, 'label': 'A_100%!'}])
        self.assertEqual(len(stashdb.library(self.database)), 1)
        self.assertEqual(stashdb.library(self.database, 'missing', 'actor'), [])

    def test_recovery_preserves_current_images_and_finished_actors_are_offline(self):
        from peach.stashdb_files import recover_images
        with self.database.write_transaction() as connection:
            actor = upsert_asset_entity(connection, kind='performer', name='Jane Doe', asset_id=1, role='performer',
                source='user:test', external_provider='stashdb', external_id=ACTOR)
            from peach.actor_details import sync
            sync(connection, actor, {'id': ACTOR, 'urls': []})
        old = self.root / 'avatars' / f'performer-{actor}.img'
        old.parent.mkdir()
        old.write_bytes(b'original-download')
        Path(str(old) + '.provenance.json').write_text(json.dumps({'provider': 'stashdb', 'external_id': ACTOR}))
        self.assertEqual(recover_images(self.config), 1)
        target = self.root / 'generated/avatars' / old.name
        self.assertEqual(target.read_bytes(), b'original-download')
        target.write_bytes(b'current-picture')
        self.assertEqual(recover_images(self.config), 0)
        self.assertEqual(target.read_bytes(), b'current-picture')
        with mock.patch('peach.stashdb_client.Client') as client:
            result = stashdb.apply_performer(self.config, self.database, actor, ACTOR)
        client.assert_not_called()
        self.assertEqual(result['skipped'], 1)
        preview = stashdb.preview(self.config, self.database, {'performer_id': actor}, client=self.client())
        self.assertEqual(preview['candidates'][0]['reasons'], ['Already up to date.'])
        self.assertEqual(self.calls, [])

    def test_completed_scan_skips_network_until_local_evidence_or_options_change(self):
        stashdb_client.save_settings(self.config, {'enabled': True, 'auto_apply': True,
            'actor_images': False, 'scene_images': True, 'correct_cast': True})
        client = self.client()
        with mock.patch('peach.stashdb_client.Client', return_value=client), mock.patch('peach.stashdb._image', return_value=None):
            first = stashdb.scan_assets(self.config, self.database, [{'id': 1}], progress=lambda **_: None, issue=lambda *_, **__: None)
        self.assertEqual(first['applied'], 1)
        count = len(self.calls)
        with self.database.write_transaction() as connection:
            connection.execute('UPDATE asset SET mutation_revision=mutation_revision+1 WHERE id=1')
        with mock.patch('peach.stashdb_client.Client', return_value=self.client()):
            second = stashdb.scan_assets(self.config, self.database, [{'id': 1}], progress=lambda **_: None, issue=lambda *_, **__: None)
        self.assertEqual(second['skipped'], 1)
        self.assertEqual(len(self.calls), count)

    def test_cast_correction_reuses_existing_actor_identity_and_keeps_its_picture(self):
        with self.database.write_transaction() as connection:
            actor = upsert_asset_entity(connection, kind='performer', name='Jane Doe', asset_id=1,
                role='performer', source='scan:filename-actors')
            token = stashdb.asset_evidence(connection, 1)[2]
        target = self.root / 'generated/avatars' / f'performer-{actor}.img'
        target.parent.mkdir(parents=True)
        target.write_bytes(b'existing-profile-picture')
        self.scenes[0]['performers'][0]['performer']['disambiguation'] = 'US'
        stashdb_client.save_settings(self.config, {'correct_cast': True, 'scene_images': False})
        result = stashdb.apply_scene(self.config, self.database, 1, SCENE, token, client=self.client(), manual=False)
        self.assertTrue(result['cast_updated'])
        self.assertEqual(target.read_bytes(), b'existing-profile-picture')
        with self.database.read_connection() as connection:
            self.assertEqual(connection.execute('SELECT entity_id FROM asset_entity WHERE asset_id=1').fetchone()[0], actor)

    def test_image_download_failure_keeps_existing_picture_and_tries_other_candidates(self):
        client = self.client()
        output = io.BytesIO()
        Image.new('RGB', (500, 800), 'gray').save(output, format='JPEG')
        client.image = mock.Mock(side_effect=[ValueError('temporary download failure'), output.getvalue()])
        prepared = stashdb._image(client, [{'url': 'https://example.org/first', 'width': 600, 'height': 900},
            {'url': 'https://example.org/second', 'width': 500, 'height': 800}], portrait=True)
        self.assertIsNotNone(prepared)
        client.image = mock.Mock(side_effect=ValueError('temporary download failure'))
        with self.assertRaisesRegex(ValueError, 'preserved'):
            stashdb._image(client, [{'url': 'https://example.org/first'}])

    def test_dismissed_scene_stays_out_of_automatic_review_until_evidence_changes(self):
        stashdb_client.save_settings(self.config, {'enabled': True})
        with self.database.read_connection() as connection:
            token = stashdb.asset_evidence(connection, 1)[2]
        self.assertTrue(stashdb.dismiss(self.config, self.database, 1, token)['ok'])
        with mock.patch('peach.stashdb_client.Client', return_value=self.client()):
            result = stashdb.scan_assets(self.config, self.database, [{'id': 1}], progress=lambda **_: None, issue=lambda *_, **__: None)
        self.assertEqual(result['skipped'], 1)
        self.assertEqual(self.calls, [])
        with self.database.write_transaction() as connection:
            connection.execute("UPDATE asset SET catalog_title='A different title' WHERE id=1")
        with self.assertRaisesRegex(ValueError, 'changed'):
            stashdb.dismiss(self.config, self.database, 1, token)

    def test_known_stashdb_actor_identity_is_used_without_name_lookup(self):
        with self.database.write_transaction() as connection:
            upsert_asset_entity(connection, kind='performer', name='Jane Doe', asset_id=1, role='performer',
                source='auto:stashdb', external_provider='stashdb', external_id=ACTOR)
        stashdb.preview(self.config, self.database, {'asset_id': 1}, client=self.client())
        queries = [json.loads(request.body)['query'] for request in self.calls]
        self.assertFalse(any('queryPerformers' in query for query in queries))

    def test_pending_review_and_empty_search_are_cached_without_repeat_requests(self):
        stashdb_client.save_settings(self.config, {'enabled': True})
        def scan():
            with mock.patch('peach.stashdb_client.Client', return_value=self.client()):
                return stashdb.scan_assets(self.config, self.database, [{'id': 1}], progress=lambda **_: None,
                    issue=lambda *_, **__: self.fail('scan must succeed'))
        self.assertEqual(scan()['review'], 1)
        count = len(self.calls)
        with self.database.write_transaction() as connection:
            connection.execute('UPDATE asset SET mutation_revision=mutation_revision+1 WHERE id=1')
        self.assertEqual(scan(), {'applied': 0, 'review': 1, 'skipped': 1})
        self.assertEqual(len(self.calls), count)
        with self.database.read_connection() as connection:
            self.assertEqual(stashdb.review_queue(self.config, self.database)[0]['preview']['token'],
                stashdb.asset_evidence(connection, 1)[2])
        stashdb_client.save_settings(self.config, {'ignore_terms': '!'})
        self.scenes = []
        self.assertEqual(scan()['review'], 0)
        count = len(self.calls)
        self.assertEqual(scan()['skipped'], 1)
        self.assertEqual(len(self.calls), count)

    def test_filename_ignores_are_literal_and_leave_filename_and_saved_metadata_intact(self):
        stashdb_client.save_settings(self.config, {'ignore_terms': '!\n[extra]'})
        with self.database.write_transaction() as connection:
            connection.execute("UPDATE asset SET name='!EvilAngel.26.10.22.Jane.Doe.[extra].mp4' WHERE id=1")
        result = stashdb.preview(self.config, self.database, {'asset_id': 1}, client=self.client())
        self.assertEqual(result['hints']['studio'], 'EvilAngel')
        self.assertEqual(result['hints']['actors'], ['Jane Doe'])
        self.assertEqual(result['automatic_match'], SCENE)
        self.assertEqual(result['hints']['filename'], '!EvilAngel.26.10.22.Jane.Doe.[extra].mp4')

    def test_confidence_threshold_changes_auto_selection_and_apply_but_keeps_conflict_guards(self):
        stashdb_client.save_settings(self.config, {'minimum_confidence': 100, 'actor_images': False, 'scene_images': False})
        result = stashdb.preview(self.config, self.database, {'asset_id': 1}, client=self.client())
        self.assertIsNone(result['automatic_match'])
        with self.assertRaisesRegex(ValueError, 'needs review'):
            stashdb.apply_scene(self.config, self.database, 1, SCENE, result['token'], client=self.client(), manual=False)
        stashdb_client.save_settings(self.config, {'minimum_confidence': 85})
        self.assertEqual(stashdb.preview(self.config, self.database, {'asset_id': 1}, client=self.client())['automatic_match'], SCENE)
        stashdb_client.save_settings(self.config, {'minimum_confidence': 50})
        self.scenes = [scene(release_date='2026-10-07')]
        self.assertIsNone(stashdb.preview(self.config, self.database, {'asset_id': 1}, client=self.client())['automatic_match'])
        for body in ({'minimum_confidence': True}, {'minimum_confidence': 49}, {'minimum_confidence': 101}, {'ignore_terms': ['!']}):
            with self.assertRaises(ValueError):
                stashdb_client.save_settings(self.config, body)

    def test_general_manual_review_count_includes_stashdb_queue_and_updates_after_dismissal(self):
        from peach.web_state import WebContract
        from peach.web_router import _get_review
        stashdb_client.save_settings(self.config, {'enabled': True})
        with mock.patch('peach.stashdb_client.Client', return_value=self.client()):
            stashdb.scan_assets(self.config, self.database, [{'id': 1}], progress=lambda **_: None, issue=lambda *_, **__: None)
        contract = WebContract(self.database.db_path, database=self.database, candidate_root=self.root/'generated',
            cover_root=self.root/'generated/covers', avatar_root=self.root/'generated/avatars', follow_state_root=self.root/'state')
        self.assertEqual(_get_review(contract, {'counts': '1'})['counts']['stashdb'], 1)
        self.assertEqual(_get_review(contract, {})['counts']['stashdb'], 1)
        with self.database.read_connection() as connection:
            token = stashdb.asset_evidence(connection, 1)[2]
        stashdb.dismiss(self.config, self.database, 1, token)
        self.assertEqual(_get_review(contract, {'counts': '1'})['counts']['stashdb'], 0)

    def test_new_media_scan_only_searches_new_scene_and_failed_applications_stay_retryable(self):
        stashdb_client.save_settings(self.config, {'enabled': True, 'auto_apply': True,
            'actor_images': False, 'scene_images': True, 'correct_cast': True})
        def scan(rows):
            with mock.patch('peach.stashdb_client.Client', return_value=self.client()), mock.patch('peach.stashdb._image', return_value=None):
                return stashdb.scan_assets(self.config, self.database, rows, progress=lambda **_: None, issue=lambda *_, **__: None)
        self.assertEqual(scan([{'id': 1}])['applied'], 1)
        with self.database.write_transaction() as connection:
            connection.execute("INSERT INTO asset(id,location,path,name,medium,duration) VALUES(2,'local','R:\\new.mp4',"
                "'EvilAngel.26.10.22.Jane.Doe.mp4','video',1200)")
        with mock.patch('peach.stashdb.preview', wraps=stashdb.preview) as preview:
            result = scan([{'id': 1}, {'id': 2}])
        self.assertEqual(result, {'applied': 1, 'review': 0, 'skipped': 1})
        self.assertEqual([call.args[2]['asset_id'] for call in preview.call_args_list], [2])
        stashdb_client.save_settings(self.config, {'actor_images': True})
        with mock.patch('peach.stashdb.apply_scene', side_effect=ValueError('temporary image failure')) as apply:
            scan([{'id': 2}])
            scan([{'id': 2}])
            self.assertEqual(apply.call_count, 2)
            pending = json.loads((self.config.directory('state') / 'stashdb-review' / '2.json').read_text(encoding='utf-8'))
            self.assertEqual(pending['apply_error'], 'temporary image failure')

    def test_failed_search_skip_is_optional_and_changed_hints_allow_retry(self):
        stashdb_client.save_settings(self.config, {'enabled': True, 'skip_failed': True})
        def scan():
            with mock.patch('peach.stashdb_client.Client', return_value=self.client()):
                return stashdb.scan_assets(self.config, self.database, [{'id': 1}], progress=lambda **_: None, issue=lambda *_, **__: None)
        with mock.patch('peach.stashdb.preview', side_effect=ValueError('temporary failure')) as preview:
            self.assertEqual(scan()['skipped'], 0)
            self.assertEqual(scan()['skipped'], 1)
            self.assertEqual(preview.call_count, 1)
            stashdb_client.save_settings(self.config, {'ignore_terms': '!'})
            self.assertEqual(scan()['skipped'], 0)
            self.assertEqual(preview.call_count, 2)
            stashdb_client.save_settings(self.config, {'skip_failed': False})
            self.assertEqual(scan()['skipped'], 0)
            self.assertEqual(preview.call_count, 3)

    def test_explicit_rematch_retries_old_failed_searches_and_resumes_completed_ids(self):
        stashdb_client.save_settings(self.config, {'enabled': True, 'skip_failed': True, 'scene_images': True, 'only_new_media': True}, database=self.database)
        with mock.patch('peach.stashdb_client.Client', return_value=self.client()), \
                mock.patch('peach.stashdb.preview', wraps=stashdb.preview) as preview:
            progress = []
            result = stashdb.scan_assets(self.config, self.database, [{'id': 1}], force=True,
                progress=lambda **values: progress.append(values), issue=lambda *_, **__: None)
            self.assertEqual(preview.call_count, 1)
            self.assertEqual(progress[-1]['rematched_asset_ids'], [1])
            stashdb.scan_assets(self.config, self.database, [{'id': 1}], force=True, completed=[1],
                progress=lambda **_: None, issue=lambda *_, **__: None)
            self.assertEqual(preview.call_count, 1)
            self.assertGreaterEqual(result.get('applied', 0) + result.get('review', 0), 1)

    def test_entity_only_explicit_rematch_works_with_automatic_and_old_media_filters_off(self):
        stashdb_client.save_settings(self.config, {'enabled': False, 'scene_images': False, 'actor_images': False,
            'only_new_media': True, 'skip_failed': True}, database=self.database)
        with self.database.write_transaction() as connection:
            upsert_asset_entity(connection, kind='performer', name='Jane Doe', asset_id=1, role='performer', source='user:test')
        client = mock.Mock(wraps=self.client())
        with mock.patch('peach.stashdb_client.Client', return_value=client):
            stashdb.scan_assets(self.config, self.database, [{'id': 1}], force=True,
                progress=lambda **_: None, issue=lambda *_, **__: None)
        client.performers.assert_called()
        client.scenes.assert_not_called()

    def test_new_media_only_uses_saved_watermark_and_manual_preview_remains_available(self):
        policy = stashdb_client.save_settings(self.config, {'enabled': True, 'only_new_media': True}, database=self.database)
        self.assertEqual(policy['new_media_after_id'], 1)
        with self.database.write_transaction() as connection:
            connection.execute("INSERT INTO asset(id,location,path,name,medium,duration) VALUES(2,'local','R:\\new.mp4',"
                "'EvilAngel.26.10.22.Jane.Doe.mp4','video',1200)")
        with mock.patch('peach.stashdb_client.Client', return_value=self.client()), mock.patch('peach.stashdb.preview', wraps=stashdb.preview) as preview:
            result = stashdb.scan_assets(self.config, self.database, [{'id': 1}, {'id': 2}], progress=lambda **_: None, issue=lambda *_, **__: None)
            self.assertEqual([call.args[2]['asset_id'] for call in preview.call_args_list], [2])
        self.assertEqual(result['skipped'], 1)
        self.assertTrue(stashdb.preview(self.config, self.database, {'asset_id': 1}, client=self.client())['candidates'])

    def test_unmatched_search_can_be_skipped_beyond_daily_cache_and_reused_ids_can_be_new(self):
        from peach.stashdb_files import search_stamp, skip_search
        stashdb_client.save_settings(self.config, {'skip_failed': True})
        policy = stashdb_client.settings(self.config)
        cached = {'evidence_token': 'evidence', 'search_policy': search_stamp(policy), 'candidates': [], 'searched_at': 0}
        self.assertTrue(skip_search(self.config, 1, 'evidence', policy, cached)[0])
        policy['skip_failed'] = False
        self.assertFalse(skip_search(self.config, 1, 'evidence', policy, cached)[0])
        policy.update(only_new_media=True, new_media_after_id=10, new_media_enabled_at='2026-10-23 10:00:00')
        self.assertFalse(skip_search(self.config, 1, 'other', policy, {}, first_seen='2026-10-24 10:00:00')[0])
