"""内部偏好接口的观看榜、评分榜与演员资料维度，只读取馆藏。"""
from collections import Counter, defaultdict
from datetime import datetime

from .actor_details import gender_filter, public
from .taste_history import _epoch, _positive_behavior_score
from .web_entity_feedback import summaries


TRAITS = {
    'ethnicity': '族裔', 'eye_color': '眼睛颜色', 'hair_color': '发色',
    'nationality': '国籍', 'measurements': '三围', 'breast_type': '胸部类型', 'height': '身高',
}


def _assets(connection, since):
    """读取范围内有观看或反馈的有效视频。"""
    since_epoch = datetime.fromisoformat(since).timestamp() if since else None
    assets = {row['id']: dict(row) for row in connection.execute(
        "SELECT a.id,COALESCE(NULLIF(a.catalog_title,''),a.name) title,a.code,a.play_count,a.play_seconds,a.rating,a.feedback,a.o_count,"
        "a.last_played,COALESCE(p.liked,0) liked FROM asset a LEFT JOIN asset_preference p "
        "ON p.asset_id=a.id AND p.profile_id='local-default' "
        "WHERE a.medium='video' AND a.disposal IS NULL AND (a.play_count>0 OR a.play_seconds>0 "
        "OR a.rating>0 OR a.o_count>0 OR a.feedback='seen' OR p.liked=1)")
        if since_epoch is None or (_epoch(row['last_played']) or 0) >= since_epoch}
    return assets


def _evidence(connection, assets, entities, actors, *, behavior=True, tag_limit=20):
    """按场景去除重复关系并汇总资料维度。"""
    links = defaultdict(set)
    for row in connection.execute('SELECT DISTINCT asset_id,entity_id FROM asset_entity'):
        if row['asset_id'] in assets and row['entity_id'] in entities:
            links[row['asset_id']].add(row['entity_id'])
    plays = Counter()
    trait_scores = Counter()
    trait_items = defaultdict(set)
    trait_names = {}
    tag_scores = Counter()
    tag_items = defaultdict(set)
    tag_entities = {}
    profiles = {}
    for aid, asset in assets.items():
        weight = _positive_behavior_score(asset, exclude_disliked=True) if behavior else 1
        for eid in links[aid]:
            kind = entities[eid]['kind']
            if kind == 'performer' and eid not in actors:
                continue
            plays[eid] += max(0, asset['play_count'] or 0)
            if not weight:
                continue
            if kind == 'tag':
                tag = entities[eid]['canonical_name'].strip().casefold()
                tag_entities.setdefault(tag, eid)
                if aid not in tag_items[tag]:
                    tag_scores[tag] += weight
                    tag_items[tag].add(aid)
            elif kind == 'performer':
                if eid not in profiles:
                    profiles[eid] = public(connection, eid)
                for key, label in TRAITS.items():
                    value = profiles[eid].get(key)
                    if value in ('', None):
                        continue
                    dimension = (label, str(value).strip().casefold())
                    trait_names.setdefault(dimension, str(value).strip())
                    # 同一场景中相同特征只贡献一次证据。
                    if aid not in trait_items[dimension]:
                        trait_scores[dimension] += weight
                        trait_items[dimension].add(aid)
    trait_keys = {label: key for key, label in TRAITS.items()}
    trait_rows = [dict(name=trait_names[(label, value)], dimension=label, trait=trait_keys[label], score=round(score, 2),
                      peach_items=len(trait_items[(label, value)]))
                  for (label, value), score in sorted(trait_scores.items(), key=lambda pair: (-pair[1], pair[0]))]
    return plays, Counter(eid for group in links.values() for eid in group), {
        'actors': trait_rows[:20],
        'actor_traits': {key: [row for row in trait_rows if row['trait'] == key][:20] for key in TRAITS},
        'scenes': [dict(name=entities[tag_entities[tag]]['canonical_name'], entity_id=tag_entities[tag],
                       score=round(score, 2), peach_items=len(tag_items[tag]))
                   for tag, score in sorted(tag_scores.items(), key=lambda pair: (-pair[1], pair[0]))[:tag_limit]],
    }


def _rankings(connection, payload, entities, actors, plays, item_counts, assets, since):
    """观看次数和已评分场景分别排序。"""
    def entity_row(eid, score):
        return dict(name=entities[eid]['canonical_name'], entity_id=eid, score=score,
                    peach_items=item_counts[eid], play_count=score)

    ranks = payload.setdefault('rankings', {})
    ratings_in_window = [row['rating'] / 20 for row in assets.values() if row.get('rating') and 0 < row['rating'] <= 100]
    prior_mean = sum(ratings_in_window) / len(ratings_in_window) if ratings_in_window else 3
    names = {entity['canonical_name'].casefold(): eid for eid, entity in entities.items() if entity['kind'] == 'performer'}
    for key in ('performers', 'browser_performers', 'peach_performers'):
        for row in ranks.get(key, []):
            if not row.get('entity_id'):
                row['entity_id'] = names.get(row.get('name', '').casefold())
        ranks[key] = [row for row in ranks.get(key, []) if row.get('entity_id') in actors]
    for kind, suffix in (('performer', 'performers'), ('studio', 'studios')):
        ids = [eid for eid, entity in entities.items() if entity['kind'] == kind
               and (kind != 'performer' or eid in actors)]
        ranks['watched_' + suffix] = [entity_row(eid, plays[eid]) for eid in
            sorted(ids, key=lambda eid: (-plays[eid], entities[eid]['canonical_name'], eid)) if plays[eid]][:20]
        ratings = summaries(connection, kind, ids, since=since)
        rated = [{**entity_row(eid, stat['average_stars']), **stat, 'play_count': None, 'peach_items': stat['rated_count']}
                 for eid, stat in ratings.items() if stat['rated_count']]
        for row in rated:
            row['weighted_stars'] = (row['rated_count'] * row['average_stars'] + 5 * prior_mean) / (row['rated_count'] + 5)
            row['score'] = row['weighted_stars']
        ranks['rated_' + suffix] = sorted(rated, key=lambda row: (
            -row['weighted_stars'], -row['rated_count'], row['name'], row['entity_id']))[:20]
    ranks['watched_scenes'] = [dict(name=row['title'] or row['code'] or str(row['id']),
        asset_id=row['id'], score=row['play_count'], play_count=row['play_count'], peach_items=1)
        for row in sorted(assets.values(), key=lambda row: (-(row['play_count'] or 0), row['id']))
        if (row['play_count'] or 0) > 0][:20]


def enrich(connection, payload, *, genders='all', since=None):
    """性别筛选只作用于演员榜和演员口味，作品与厂牌保留完整观看证据。"""
    clause, params = gender_filter(genders)
    actors = {row['id'] for row in connection.execute(
        "SELECT e.id FROM entity e WHERE e.kind='performer'" + clause, params)}
    entities = {row['id']: dict(row) for row in connection.execute(
        "SELECT id,kind,canonical_name FROM entity WHERE kind IN ('performer','studio','tag')")}
    assets = _assets(connection, since)
    plays, item_counts, payload['tastes'] = _evidence(connection, assets, entities, actors)
    _rankings(connection, payload, entities, actors, plays, item_counts, assets, since)
