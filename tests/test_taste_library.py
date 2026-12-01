"""内部偏好排名使用隔离账本验证，不读取个人数据。"""
import json
import tempfile
import unittest
from pathlib import Path

from peach.entities import upsert_asset_entity
from peach.migrations import upgrade
from peach.repository import LedgerDatabase
from peach.web_taste_library import enrich
from peach.taste_history import build_taste_dashboard, import_history_exports


class TasteLibraryTests(unittest.TestCase):
    def test_rated_rankings_use_scene_count_without_changing_average(self):
        with self.database.write_transaction() as connection:
            for aid in range(100, 131):
                score = 96 if aid < 120 else 100 if aid == 120 else 40
                connection.execute("INSERT INTO asset(id,location,path,name,medium,rating) VALUES(?,'local',?,?,'video',?)",
                    (aid, f'R:\\rated-{aid}.mp4', f'rated-{aid}', score))
                if aid <= 120:
                    name = 'Consistent' if aid < 120 else 'One Perfect'
                    for kind in ('performer', 'studio'):
                        upsert_asset_entity(connection, kind=kind, name=name, asset_id=aid, role=kind, source='test')
        ranks = self.view()['rankings']
        for key in ('rated_performers', 'rated_studios'):
            rows = ranks[key]
            self.assertEqual(rows[0]['name'], 'Consistent')
            self.assertEqual(rows[0]['average_stars'], 4.8)
            self.assertEqual(rows[0]['rated_count'], 20)
            perfect = next(row for row in rows if row['name'] == 'One Perfect')
            self.assertEqual(perfect['average_stars'], 5)
            self.assertGreater(rows[0]['weighted_stars'], perfect['weighted_stars'])

    def test_taste_windows_include_one_day_and_six_months(self):
        from datetime import UTC, datetime, timedelta
        from peach.web_stats import _taste_since
        now = datetime.now(UTC)
        self.assertLess(abs((now - datetime.fromisoformat(_taste_since('24h')) - timedelta(days=1)).total_seconds()), 3)
        self.assertLess(abs((now - datetime.fromisoformat(_taste_since('180d')) - timedelta(days=180)).total_seconds()), 3)

    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        self.database = LedgerDatabase(self.root / 'ledger.db')
        upgrade(self.database.db_path, Path(__file__).resolve().parents[1] / 'migrations')
        with self.database.write_transaction() as connection:
            for aid, plays, rating, medium, disposal in (
                (1, 3, 90, 'video', None), (2, 7, 50, 'video', None),
                (3, 1, None, 'video', None), (4, 99, 100, 'image', None),
                (5, 88, 100, 'video', 'trash'), (6, 2, 80, 'video', None)):
                connection.execute("INSERT INTO asset(id,location,path,name,catalog_title,medium,disposal,play_count,rating,last_played) "
                    "VALUES(?,'local',?,?,?, ?,?,?,?,?)", (aid, f'R:\\{aid}.mp4', str(aid), f'Scene {aid}', medium, disposal, plays, rating,
                    1700000000 if aid == 6 else 1800000000))
                self.actor = upsert_asset_entity(connection, kind='performer', name='Actor A', asset_id=aid, role='performer', source='test')
                self.studio = upsert_asset_entity(connection, kind='studio', name='Studio A', asset_id=aid, role='studio', source='test')
                upsert_asset_entity(connection, kind='tag', name='Comedy', asset_id=aid, role='tag', source='test')
            self.other = upsert_asset_entity(connection, kind='performer', name='Actor B', asset_id=1, role='performer', source='test')
            upsert_asset_entity(connection, kind='performer', name='Actor A', asset_id=1, role='performer', source='another')
            for eid, gender in ((self.actor, 'FEMALE'), (self.other, 'MALE')):
                connection.execute('UPDATE entity SET metadata_json=? WHERE id=?', (json.dumps({
                    'stashdb_profile': {'gender': gender, 'ethnicity': 'WHITE', 'eye_color': 'BLUE'},
                    'actor_profile_edits': {'eye_color': 'GREEN'} if gender == 'FEMALE' else {}}), eid))

    def view(self, **kwargs):
        payload = {'rankings': {'browser_performers': [{'entity_id': self.actor}, {'entity_id': self.other}]}}
        with self.database.read_connection() as connection:
            enrich(connection, payload, **kwargs)
        return payload

    def test_rankings_filter_actors_and_exclude_unrated_deleted_and_images(self):
        view = self.view(genders='FEMALE')
        ranks = view['rankings']
        self.assertEqual([row['entity_id'] for row in ranks['watched_performers']], [self.actor])
        self.assertEqual(ranks['watched_performers'][0]['play_count'], 13)
        self.assertEqual([row['asset_id'] for row in ranks['watched_scenes']], [2, 1, 6, 3])
        self.assertAlmostEqual(ranks['rated_performers'][0]['average_stars'], 11 / 3)
        self.assertEqual(ranks['rated_performers'][0]['rated_count'], 3)
        self.assertEqual(ranks['browser_performers'], [{'entity_id': self.actor}])
        self.assertEqual(self.view(genders='none')['rankings']['watched_performers'], [])
        self.assertEqual(len(self.view()['rankings']['watched_performers']), 2)

    def test_traits_use_manual_values_and_count_each_scene_once(self):
        view = self.view()
        traits = {(row['dimension'], row['name']): row for row in view['tastes']['actors']}
        self.assertEqual(traits['族裔', 'WHITE']['peach_items'], 4)
        self.assertEqual(traits['眼睛颜色', 'GREEN']['peach_items'], 4)
        self.assertEqual(traits['眼睛颜色', 'BLUE']['peach_items'], 1)
        self.assertEqual(view['tastes']['scenes'][0]['peach_items'], 4)
        male = self.view(genders='MALE')
        self.assertEqual([row['entity_id'] for row in male['rankings']['rated_performers']], [self.other])
        self.assertNotIn('GREEN', [row['name'] for row in male['tastes']['actors']])

    def test_time_window_applies_to_ratings_views_and_tastes(self):
        with self.database.write_transaction() as connection:
            connection.execute("UPDATE asset SET last_played='2027-01-15T00:00:00+00:00' WHERE id=1")
            connection.execute("UPDATE asset SET last_played='2023-01-15T00:00:00+00:00' WHERE id=6")
        view = self.view(since='2026-01-01T00:00:00+00:00')
        actor = next(row for row in view['rankings']['rated_performers'] if row['entity_id'] == self.actor)
        self.assertEqual(actor['rated_count'], 2)
        self.assertEqual(view['rankings']['watched_scenes'][0]['play_count'], 7)
        self.assertEqual(view['tastes']['scenes'][0]['peach_items'], 3)
        with self.assertRaises(ValueError):
            self.view(genders='invalid')

    def test_taste_columns_are_limited_to_twenty_dimensions(self):
        with self.database.write_transaction() as connection:
            for index in range(35):
                upsert_asset_entity(connection, kind='tag', name=f'Tag {index}', asset_id=1, role='tag', source='test')
            for index, eid in enumerate((self.actor, self.other)):
                values = {key: f'Value {index}' for key in ('ethnicity', 'eye_color', 'hair_color', 'nationality', 'measurements', 'breast_type')}
                values['height'] = 170 + index
                connection.execute('UPDATE entity SET metadata_json=? WHERE id=?', (json.dumps({'stashdb_profile': values}), eid))
        view = self.view()
        self.assertEqual(len(view['tastes']['actors']), 14)
        self.assertEqual(len(view['tastes']['scenes']), 20)
        from peach.web_stats_rankings import rankings
        with self.database.read_connection() as connection:
            self.assertEqual(len(rankings(connection)['scene_tags']), 30)
        self.assertEqual(self.view(genders='none')['tastes']['actors'], [])

    def test_statistics_include_unwatched_library_scenes(self):
        from peach.web_stats_rankings import rankings
        with self.database.write_transaction() as connection:
            connection.execute("INSERT INTO asset(id,location,path,name,medium) VALUES(99,'local','R:\\unwatched.mp4','Unwatched','video')")
            upsert_asset_entity(connection, kind='performer', name='Unwatched Actor', asset_id=99, role='performer', source='test')
            upsert_asset_entity(connection, kind='tag', name='Unwatched Tag', asset_id=99, role='tag', source='test')
            upsert_asset_entity(connection, kind='performer', name='Actor A', asset_id=99, role='performer', source='test', update_entity_metadata=False)
            view = rankings(connection)
        self.assertIn(99, [row['id'] for row in view['scenes']])
        self.assertEqual(view['traits']['eye_color'][0]['peach_items'], 5)
        self.assertEqual(view['traits']['eye_color'][0]['score'], 5)
        self.assertIn('Unwatched Tag', [row['name'] for row in view['scene_tags']])
        self.assertNotIn('Unwatched Tag', [row['name'] for row in self.view()['tastes']['scenes']])

    def test_trait_and_tag_case_variants_count_each_video_once(self):
        from peach.web_taste_library import _evidence
        with self.database.write_transaction() as connection:
            for eid, value in ((self.actor, 'NATURAL'), (self.other, 'natural')):
                connection.execute('UPDATE entity SET metadata_json=? WHERE id=?', (json.dumps({
                    'stashdb_profile': {'breast_type': value, 'nationality': 'RU' if eid == self.actor else 'ru'}}), eid))
            tag = upsert_asset_entity(connection, kind='tag', name='Alternate', asset_id=1, role='tag', source='test')
            entities = {row['id']: dict(row) for row in connection.execute(
                "SELECT id,kind,canonical_name FROM entity WHERE kind IN ('performer','tag')")}
            entities[tag]['canonical_name'] = 'comedy'
            assets = {aid: {'play_count': 1} for aid in (1, 2, 3, 6)}
            _, _, evidence = _evidence(connection, assets, entities, {self.actor, self.other}, behavior=False)
            _, _, taste = _evidence(connection, assets, entities, {self.actor, self.other})
        self.assertEqual(len(evidence['actor_traits']['breast_type']), 1)
        self.assertEqual(evidence['actor_traits']['breast_type'][0]['peach_items'], 4)
        self.assertEqual(len(evidence['actor_traits']['nationality']), 1)
        self.assertEqual(len(evidence['scenes']), 1)
        self.assertEqual(evidence['scenes'][0]['peach_items'], 4)
        self.assertEqual(evidence['scenes'][0]['score'], 4)
        self.assertEqual(len(taste['actor_traits']['breast_type']), 1)
        self.assertEqual(taste['actor_traits']['breast_type'][0]['peach_items'], 4)
        self.assertEqual(len(taste['scenes']), 1)
        self.assertEqual(taste['scenes'][0]['peach_items'], 4)
        self.assertEqual(taste['scenes'][0]['score'], taste['actor_traits']['breast_type'][0]['score'])

    def test_each_trait_dimension_has_twenty_candidates(self):
        with self.database.write_transaction() as connection:
            for index in range(30):
                eid = upsert_asset_entity(connection, kind='performer', name=f'Actor {index}', asset_id=1, role='performer', source='test')
                connection.execute('UPDATE entity SET metadata_json=? WHERE id=?', (json.dumps({
                    'stashdb_profile': {'height': 150 + index, 'hair_color': f'Hair {index}'}}), eid))
        view = self.view()['tastes']
        self.assertEqual(len(view['actor_traits']['height']), 20)
        self.assertEqual(len(view['actor_traits']['hair_color']), 20)

    def test_browser_actor_signals_follow_the_selected_gender(self):
        with self.database.write_transaction() as connection:
            connection.execute('UPDATE entity SET metadata_json=? WHERE id=?', (json.dumps({
                'gender': 'male', 'stashdb_profile': {'gender': 'MALE'}}), self.other))
        exported = self.root / 'history.json'
        exported.write_text(json.dumps([{'url': 'https://onlyfans.com/demo_actor', 'dt': 1800000000,
            'metadata': {'title': 'Actor B interview', 'description': None, 'preview_image': None, 'duration': None}}]), encoding='utf-8')
        store = self.root / 'history.sqlite'
        import_history_exports([exported], store, host='test')
        with self.database.read_connection() as connection:
            male = build_taste_dashboard(store, connection, genders='MALE')
            female = build_taste_dashboard(store, connection, genders='FEMALE')
            all_actors = build_taste_dashboard(store, connection, genders='all')
        self.assertEqual([row['name'] for row in male['rankings']['browser_performers']], ['Actor B'])
        self.assertEqual(female['rankings']['browser_performers'], [])
        self.assertEqual([row['name'] for row in all_actors['rankings']['browser_performers']], ['Actor B'])
