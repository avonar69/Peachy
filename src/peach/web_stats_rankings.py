"""全馆藏的演员作品数与场景播放次数排行。"""
from .web_taste_library import _evidence


def rankings(connection):
    actors = [dict(row) for row in connection.execute(
        "SELECT e.id,e.canonical_name name,count(DISTINCT a.id) scenes,"
        "sum(COALESCE(a.play_count,0)) plays FROM entity e "
        "JOIN (SELECT DISTINCT asset_id,entity_id FROM asset_entity) ae ON ae.entity_id=e.id "
        "JOIN asset a ON a.id=ae.asset_id WHERE e.kind='performer' AND a.medium='video' "
        "AND a.disposal IS NULL GROUP BY e.id ORDER BY scenes DESC,plays DESC,e.id LIMIT 20")]
    scenes = [dict(row) for row in connection.execute(
        "SELECT id,COALESCE(NULLIF(catalog_title,''),name) name,COALESCE(play_count,0) plays "
        "FROM asset WHERE medium='video' AND disposal IS NULL "
        "ORDER BY plays DESC,COALESCE(rating,0) DESC,id LIMIT 20")]
    assets = {row['id']: dict(row) for row in connection.execute(
        "SELECT id,play_count FROM asset WHERE medium='video' AND disposal IS NULL")}
    entities = {row['id']: dict(row) for row in connection.execute(
        "SELECT id,kind,canonical_name FROM entity WHERE kind IN ('performer','tag')")}
    performer_ids = {eid for eid, entity in entities.items() if entity['kind'] == 'performer'}
    _, _, evidence = _evidence(connection, assets, entities, performer_ids, behavior=False)
    return {'actors': actors, 'scenes': scenes, 'traits': evidence['actor_traits'], 'scene_tags': evidence['scenes']}
