"""全馆藏的演员特征、场景标签及播放排行。"""
from .web_taste_library import _evidence


def rankings(connection):
    scenes = [dict(row) for row in connection.execute(
        "SELECT id,COALESCE(NULLIF(catalog_title,''),name) name,COALESCE(play_count,0) plays "
        "FROM asset WHERE medium='video' AND disposal IS NULL "
        "ORDER BY plays DESC,COALESCE(rating,0) DESC,id LIMIT 20")]
    assets = {row['id']: dict(row) for row in connection.execute(
        "SELECT id,play_count FROM asset WHERE medium='video' AND disposal IS NULL")}
    entities = {row['id']: dict(row) for row in connection.execute(
        "SELECT id,kind,canonical_name FROM entity WHERE kind IN ('performer','tag')")}
    performer_ids = {eid for eid, entity in entities.items() if entity['kind'] == 'performer'}
    _, _, evidence = _evidence(connection, assets, entities, performer_ids, behavior=False, tag_limit=30)
    return {'scenes': scenes, 'traits': evidence['actor_traits'], 'scene_tags': evidence['scenes']}
