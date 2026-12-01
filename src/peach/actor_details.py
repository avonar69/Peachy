"""演员资料的来源快照、手工覆盖和公开读写契约。"""
import json
from datetime import date
from urllib.parse import urlsplit
from uuid import UUID

from .entities import normalize_entity_name
from .performer_header import age_on
from .performer_profiles import read_profile

GENDERS = ('MALE', 'FEMALE', 'TRANSGENDER_MALE', 'TRANSGENDER_FEMALE', 'INTERSEX', 'NON_BINARY')
FIELDS = ('gender', 'birth_date', 'career_start_year', 'career_end_year', 'height', 'measurements',
          'breast_type', 'nationality', 'ethnicity', 'eye_color', 'hair_color')


class ActorDetailsError(ValueError):
    """演员表单可直接展示的校验原因。"""

    def __init__(self, message, *, conflicting_actor=None):
        super().__init__(message)
        self.conflicting_actor = conflicting_actor


def stashdb_identity(value):
    """只接收 StashDB 演员页并归一化身份。"""
    try:
        parsed = urlsplit(value)
    except ValueError:
        raise ActorDetailsError('Enter a valid StashDB performer URL.') from None
    parts = parsed.path.strip('/').split('/')
    if (parsed.scheme != 'https' or parsed.netloc.lower() != 'stashdb.org'
            or parsed.query or parsed.fragment or len(parts) != 2 or parts[0] != 'performers'):
        raise ActorDetailsError('Enter a valid StashDB performer URL.')
    try:
        return str(UUID(parts[1]))
    except ValueError:
        raise ActorDetailsError('Enter a valid StashDB performer URL.') from None


def _bind_url(connection, entity_id, value):
    if value is None:
        return
    remote = stashdb_identity(value) if value else ''
    conflict = connection.execute("SELECT e.id,e.canonical_name FROM entity_external_ref x JOIN entity e ON e.id=x.entity_id "
        "WHERE x.provider='stashdb' AND x.external_kind='performer' AND x.external_id=? AND x.entity_id<>?",
        (remote, entity_id)).fetchone() if remote else None
    if conflict:
        raise ActorDetailsError(f'This StashDB performer is already linked to "{conflict[1]}". '
            'Review and merge the duplicate actors to use this URL.',
            conflicting_actor={'id': conflict[0], 'name': conflict[1]})
    connection.execute("DELETE FROM entity_external_ref WHERE entity_id=? AND provider='stashdb' "
        "AND external_kind='performer'", (entity_id,))
    if remote:
        connection.execute("INSERT INTO entity_external_ref(entity_id,provider,external_kind,external_id,metadata_json) "
            "VALUES(?,'stashdb','performer',?,?)", (entity_id, remote, json.dumps({'source': 'manual'})))


def _links(performer):
    result = {}
    for item in performer.get('urls') or []:
        url = str(item.get('url') or '').strip()
        try:
            parsed = urlsplit(url)
        except ValueError:
            continue
        if parsed.scheme not in ('http', 'https') or not parsed.hostname or parsed.username or parsed.password:
            continue
        result.setdefault(url, {'url': url, 'label': str((item.get('site') or {}).get('name') or parsed.hostname)})
    return list(result.values())


def gender_filter(value):
    """在分页与随机抽样之前按来源资料或手工覆盖筛选，缺失值归未知。"""
    if not value or value == 'all':
        return '', []
    selected = list(dict.fromkeys(value.split(',')))
    if set(selected) - set((*GENDERS, 'UNKNOWN', 'none')):
        raise ValueError('Choose valid actor genders.')
    field = "COALESCE(json_extract(e.metadata_json,'$.actor_profile_edits.gender'),json_extract(e.metadata_json,'$.stashdb_profile.gender'),'')"
    normalized = "CASE WHEN " + field + " IN (" + ','.join("'" + item + "'" for item in GENDERS) + ") THEN " + field + " ELSE 'UNKNOWN' END"
    return ' AND ' + normalized + ' IN (' + ','.join('?' for _ in selected) + ') ', selected


def metadata(connection, entity_id):
    row = connection.execute("SELECT metadata_json FROM entity WHERE id=? AND kind='performer'", (entity_id,)).fetchone()
    if not row:
        raise ValueError('Choose an actor from your library.')
    return json.loads(row[0] or '{}')


def public(connection, entity_id, today=None):
    stored = metadata(connection, entity_id)
    source = stored.get('stashdb_profile') or {}
    edits = stored.get('actor_profile_edits') or {}
    legacy = read_profile(connection, entity_id) or {}
    fallback = {'birth_date': legacy.get('birth_date') or '', 'height': legacy.get('height_cm') or '',
        'career_start_year': legacy.get('debut_year') or '', 'career_end_year': legacy.get('active_until') or ''}
    if any(legacy.get(key) for key in ('bust_cm', 'waist_cm', 'hip_cm')):
        fallback['measurements'] = ' / '.join(str(legacy.get(key) or '—') for key in ('bust_cm', 'waist_cm', 'hip_cm'))
    values = {**fallback, **{key: value for key, value in source.items() if value != ''}, **edits}
    result = {key: values.get(key, '') for key in FIELDS}
    birth = result['birth_date']
    age = age_on(birth, today or date.today()) if birth else None
    if age is not None and age >= 0:
        result['age'] = age
    result['edited_fields'] = list(edits)
    binding = connection.execute("SELECT external_id FROM entity_external_ref WHERE entity_id=? "
        "AND provider='stashdb' AND external_kind='performer' ORDER BY external_id LIMIT 1", (entity_id,)).fetchone()
    result['stashdb_url'] = f'https://stashdb.org/performers/{binding[0]}' if binding else ''
    result['stashdb_links'] = source.get('links', []) if binding and source.get('id') == binding[0] else []
    return result


def sync(connection, entity_id, performer):
    stored = metadata(connection, entity_id)
    measurements = {'band_size': performer.get('band_size'), 'cup_size': performer.get('cup_size'),
        'waist': performer.get('waist_size'), 'hip': performer.get('hip_size')}
    band = str(measurements.get('band_size') or '') + str(measurements.get('cup_size') or '')
    size = ' / '.join(str(value or '—') for value in (band, measurements.get('waist'), measurements.get('hip')))
    stored['stashdb_profile'] = {
        'id': performer.get('id') or '', 'links': _links(performer),
        **{key: performer.get(key) or '' for key in FIELDS if key not in ('measurements', 'nationality')},
        'measurements': size if any(measurements.values()) else '', 'nationality': performer.get('country') or '',
    }
    connection.execute('UPDATE entity SET metadata_json=? WHERE id=?', (json.dumps(stored), entity_id))
    connection.execute("DELETE FROM entity_alias WHERE entity_id=? AND source='stashdb:alias'", (entity_id,))
    for alias in performer.get('aliases') or []:
        alias = ' '.join(str(alias).split())
        if alias and len(alias) <= 200:
            connection.execute('INSERT OR IGNORE INTO entity_alias(entity_id,alias,normalized_alias,source,confidence) '
                "VALUES(?,?,?,'stashdb:alias',1)", (entity_id, alias, normalize_entity_name(alias)))


def _clean_values(values):
    """校验并规范化可编辑资料，空值表示撤销手动覆盖。"""
    if not isinstance(values, dict) or set(values) - {*FIELDS, 'stashdb_url'}:
        raise ActorDetailsError('Enter valid actor details.')
    cleaned = {}
    for key, value in values.items():
        if value is None:
            cleaned[key] = None
            continue
        if not isinstance(value, str) or len(value) > 200:
            raise ActorDetailsError('Enter valid actor details.')
        value = value.strip()
        if key == 'gender' and value and value not in GENDERS:
            raise ActorDetailsError('Choose valid actor genders.')
        if value and key == 'birth_date':
            try:
                if date.fromisoformat(value) > date.today():
                    raise ValueError()
            except ValueError:
                raise ActorDetailsError('Enter a valid birthdate in YYYY-MM-DD format.') from None
        if value and key in ('height', 'career_start_year', 'career_end_year'):
            maximum = 300 if key == 'height' else date.today().year + 1
            if not value.isdigit() or not 1 <= int(value) <= maximum:
                raise ActorDetailsError('Enter a valid height or career year.')
        cleaned[key] = value
    return cleaned


def write(contract, body, *, connection=None):
    entity_id = body.get('entity_id')
    if type(entity_id) is not int or entity_id < 1:
        raise ValueError('Choose an actor from your library.')
    cleaned = _clean_values(body.get('values'))
    from contextlib import nullcontext
    owns_transaction = connection is None
    with contract.database.write_transaction() if owns_transaction else nullcontext(connection) as connection:
        stored = metadata(connection, entity_id)
        if 'stashdb_url' in cleaned:
            _bind_url(connection, entity_id, cleaned.pop('stashdb_url'))
        edits = stored.setdefault('actor_profile_edits', {})
        for key, value in cleaned.items():
            if value is None:
                edits.pop(key, None)
            else:
                edits[key] = value
        merged = {**(stored.get('stashdb_profile') or {}), **edits}
        career_changed = any(key in cleaned for key in ('career_start_year', 'career_end_year'))
        if career_changed and merged.get('career_start_year') and merged.get('career_end_year') and int(merged['career_start_year']) > int(merged['career_end_year']):
            raise ActorDetailsError('Career end must be on or after career start.')
        connection.execute('UPDATE entity SET metadata_json=? WHERE id=?', (json.dumps(stored), entity_id))
        result = {'ok': True, 'actor_details': public(connection, entity_id)}
    if owns_transaction:
        contract.cache_bust()
    return result


def write_selected(contract, body):
    """所选演员共用一次事务，仅覆盖明确提交的资料字段。"""
    identifiers = body.get('entity_ids')
    if not isinstance(identifiers, list) or not 1 <= len(identifiers) <= 2000 or any(type(value) is not int or value < 1 for value in identifiers) or len(set(identifiers)) != len(identifiers):
        raise ActorDetailsError('Choose 1–2000 actors from your library.')
    values = body.get('values')
    if not isinstance(values, dict) or not values or 'stashdb_url' in values:
        raise ActorDetailsError('Choose shared actor details to edit. StashDB URLs must be edited individually.')
    with contract.database.write_transaction() as connection:
        for identifier in identifiers:
            write(contract, {'entity_id': identifier, 'values': values}, connection=connection)
    contract.cache_bust()
    return {'ok': True, 'updated': len(identifiers)}
