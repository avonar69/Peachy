"""全馆藏的演员作品数与场景播放次数排行。"""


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
    return {'actors': actors, 'scenes': scenes}
