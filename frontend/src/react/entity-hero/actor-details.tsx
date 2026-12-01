/* 演员资料使用来源快照与手工覆盖，编辑后刷新同一份实体查询。 */
import { useState } from 'react';
import { Button } from '@/components/base/buttons/button';
import { Input } from '@/components/base/input/input';
import { ApiError, apiSend, errorMessage } from '../../api';
import { ModalFrame } from '../components/modal-frame';
import { useAction, busyProps } from '../settings/use-action';
import type { FactRow } from './entity-hero';
import { translate } from '../../i18n';
import { countryName } from '../../core/countries';
import { ACTOR_GENDERS } from '../../actor-genders';
import { Select, SelectItem } from '@/components/base/select/select';
import { RiEditLine, RiLinksLine } from '@remixicon/react';
import { ActorMergeDialog, type ActorMergeResult } from '../components/actor-merge-dialog';

export const ACTOR_FIELDS = [
  ['gender', 'Gender'],
  ['career_start_year', 'Career start year'], ['career_end_year', 'Career end year'],
  ['birth_date', 'Birthdate'], ['height', 'Height (cm)'], ['measurements', 'Measurements'],
  ['breast_type', 'Breast type'], ['nationality', 'Nationality'], ['ethnicity', 'Ethnicity'],
  ['eye_color', 'Eye color'], ['hair_color', 'Hair color'],
  ['stashdb_url', 'StashDB URL'],
] as const;
type Field = typeof ACTOR_FIELDS[number][0];
export type ActorDetails = Partial<Record<Field, string | number>> & { age?: number; edited_fields?: string[];
  stashdb_links?: { url: string; label: string }[] };

export function actorFactRows(details: ActorDetails): FactRow[] {
  const values = ACTOR_FIELDS.filter(([key]) => !key.startsWith('career_') && key !== 'stashdb_url').map(([key, label]) => {
    let text = String(details[key] || '');
    if (key === 'nationality') text = countryName(text);
    if (key === 'gender') text = translate(ACTOR_GENDERS.find(([value]) => value === text)?.[1] || 'Unknown');
    if (key === 'birth_date' && text && details.age !== undefined) text += ` (${translate('{0} years old').replace('{0}', String(details.age))})`;
    if (['breast_type', 'ethnicity', 'eye_color', 'hair_color'].includes(key)) text = translate(text.toLowerCase().replaceAll('_', ' '));
    const glyph = key === 'birth_date' ? 'cake' : key === 'nationality' || key === 'ethnicity' ? 'globe'
      : key === 'eye_color' ? 'eye' : key === 'height' || key === 'measurements' ? 'ruler' : 'user-round';
    return { glyph, label, parts: [{ text: text || '—', tone: 'plain' as const }] };
  });
  const start = details.career_start_year, end = details.career_end_year;
  return [{ glyph: 'calendar-range', label: 'Career', parts: [{
    text: start || end ? `${translate(end ? 'Retired' : 'Active')} (${start || '—'} – ${end || translate('Present')})` : '—', tone: 'plain' as const }] }, ...values];
}

export function ActorDetailsEditor({ entityId, details, onSaved, onMerged, receipt, iconOnly = false }: {
  entityId: number; details: ActorDetails; onSaved(): void; receipt(message: string): void; iconOnly?: boolean;
  onMerged?(result: ActorMergeResult): void;
}) {
  const [open, setOpen] = useState(false);
  const [values, setValues] = useState<ActorDetails>({});
  const [conflict, setConflict] = useState<{ id: number; name: string } | null>(null);
  const [merging, setMerging] = useState(false);
  const action = useAction();
  const save = (reset = false) => {
    setConflict(null);
    const changed = Object.fromEntries(ACTOR_FIELDS.filter(([key]) => reset || String(values[key] || '') !== String(details[key] || ''))
      .map(([key]) => [key, reset ? null : String(values[key] || '')]));
    void action.run('save', signal => apiSend('/api/actor-details', { entity_id: entityId, values: changed }, 'POST', signal), () => {
      setOpen(false); onSaved(); receipt('Actor details saved.');
    }, cause => {
      const body = cause instanceof ApiError ? cause.body as { error?: string; message?: string; conflicting_actor?: { id: number; name: string } } | null : null;
      const actor = body?.error === 'actor details invalid' ? body.conflicting_actor : null;
      if (actor && Number.isSafeInteger(actor.id) && actor.id > 0 && actor.id !== entityId && typeof actor.name === 'string') setConflict(actor);
      action.setError(body?.error === 'actor details invalid' && typeof body.message === 'string'
        ? body.message : errorMessage(cause));
    });
  };
  return <>
    <Button type="button" variant="secondary" iconOnly={iconOnly} size={iconOnly ? 'small' : 'medium'} leadingIcon={iconOnly ? RiEditLine : undefined}
      aria-label="Edit actor info" title={translate('Edit actor info')} onClick={() => { setValues(details); setConflict(null); action.setError(''); setOpen(true); }}>{iconOnly ? null : 'Edit actor info'}</Button>
    {merging && conflict ? <ActorMergeDialog ids={[entityId, conflict.id]} onClose={() => setMerging(false)}
      note="Unsaved profile edits are not applied by merging." onMerged={result => {
        setMerging(false); setOpen(false); setConflict(null); receipt('Actor changes saved.');
        if (onMerged) onMerged(result); else onSaved();
      }} /> : null}
    <ModalFrame isOpen={open && !merging} onOpenChange={setOpen} width="form" label="Edit actor info">
      <form className="flex min-w-0 flex-col gap-4 p-5" onSubmit={event => { event.preventDefault(); save(); }}>
        <h2 className="text-title-2-medium">Edit actor info</h2>
        {ACTOR_FIELDS.map(([key, label]) => key === 'gender' ? <Select key={key} aria-label="Gender"
          selectedKey={String(values.gender || 'UNKNOWN')}
          onSelectionChange={value => setValues(previous => ({ ...previous, gender: value === 'UNKNOWN' ? '' : String(value) }))}>
          {ACTOR_GENDERS.map(([value, text]) => <SelectItem key={value} id={value} textValue={text}>{text}</SelectItem>)}
        </Select> : <Input key={key} label={label}
          type={key === 'stashdb_url' ? 'url' : key === 'birth_date' ? 'date' : key === 'height' || key.startsWith('career_') ? 'number' : 'text'}
          value={String(values[key] || '')} onChange={value => {
            setValues(previous => ({ ...previous, [key]: value }));
            if (key === 'stashdb_url') { setConflict(null); action.setError(''); }
          }} />)}
        {action.error ? <p role="alert">{action.error}</p> : null}
        {conflict ? <Button type="button" variant="secondary" onClick={() => setMerging(true)}>Merge duplicate actors</Button> : null}
        <div className="flex flex-wrap justify-end gap-2">
          <Button type="button" variant="secondary" onClick={() => save(true)} {...busyProps(action.busy === 'save')}>Use synced info</Button>
          <Button type="button" variant="secondary" onClick={() => setOpen(false)}>Cancel</Button>
          <Button type="submit" {...busyProps(action.busy === 'save')}>Save actor info</Button>
        </div>
      </form>
    </ModalFrame>
  </>;
}

export function ActorLinks({ details }: { details: ActorDetails }) {
  const [open, setOpen] = useState(false);
  return <>
    <Button type="button" size="small" variant="secondary" iconOnly leadingIcon={RiLinksLine}
      aria-label="StashDB links" title="StashDB links" onClick={() => setOpen(true)} />
    <ModalFrame isOpen={open} onOpenChange={setOpen} width="form" label="StashDB links">
      <div className="flex min-w-0 flex-col gap-4 p-5">
        <h2 className="text-title-2-medium">StashDB links</h2>
        {details.stashdb_links?.length ? <ul className="flex flex-col gap-3">{details.stashdb_links.map(link =>
          <li key={link.url}><a className="break-all text-text-primary underline" href={link.url} target="_blank" rel="noopener noreferrer">{link.label}<small className="block text-text-secondary">{link.url}</small></a></li>)}</ul>
          : <p>No synced links. Rematch metadata or resync actors to fetch links.</p>}
        <Button type="button" variant="secondary" onClick={() => setOpen(false)}>Close</Button>
      </div>
    </ModalFrame>
  </>;
}
