/* 演员名册的明确选择、共享资料编辑与带备份的合并。 */
import { useState } from 'react';
import { Button } from '@/components/base/buttons/button';
import { Checkbox } from '@/components/base/checkbox/checkbox';
import { Input } from '@/components/base/input/input';
import { Select, SelectItem } from '@/components/base/select/select';
import { apiGet, apiSend, ApiError, errorMessage } from '../../api';
import { ACTOR_GENDERS } from '../../actor-genders';
import { ACTOR_FIELDS } from '../entity-hero/actor-details';
import { ModalFrame } from '../components/modal-frame';
import { SelectionDock } from '../components/selection-dock';
import { useAction, busyProps } from '../settings/use-action';
import type { IndexPerson } from './index-data';

type MergeActor = { id: number; name: string; token: string; scenes: number };
type Preview = { actors: MergeActor[]; conflicts: string[] };

export function ActorSelection({ items, selected, onClear, onSaved }: {
  items: IndexPerson[]; selected: ReadonlySet<number>; onClear(): void; onSaved(): void;
}) {
  const [mode, setMode] = useState<'edit' | 'merge' | null>(null);
  const [values, setValues] = useState<Record<string, string>>({});
  const [preview, setPreview] = useState<Preview | null>(null);
  const [target, setTarget] = useState('');
  const [confirmed, setConfirmed] = useState(false);
  const [receipt, setReceipt] = useState('');
  const action = useAction();
  const ids = [...selected];
  const fail = (cause: unknown) => {
    const body = cause instanceof ApiError ? cause.body as { message?: string } | null : null;
    action.setError(body?.message || errorMessage(cause));
  };
  const done = () => { setMode(null); onClear(); onSaved(); setReceipt('Actor changes saved.'); };
  const startMerge = () => {
    action.setError(''); setConfirmed(false); setPreview(null); setMode('merge');
    void action.run('preview', signal => apiGet<Preview>(`/api/actor-merge?mode=selected&actor_ids=${ids.join(',')}`, signal), data => {
      setPreview(data); setTarget(String(data.actors[0].id));
    }, fail);
  };
  const save = () => {
    if (mode === 'edit') {
      void action.run('save', signal => apiSend('/api/actor-details/selected', { entity_ids: ids, values }, 'POST', signal), done, fail);
    } else if (preview && confirmed) {
      void action.run('save', signal => apiSend('/api/actor-merge', {
        action: 'selected', actor_id: Number(target), merge_ids: preview.actors.filter(actor => actor.id !== Number(target)).map(actor => actor.id),
        name: preview.actors.find(actor => actor.id === Number(target))?.name, confirmed: true,
        expected: Object.fromEntries(preview.actors.map(actor => [String(actor.id), actor.token])),
      }, 'POST', signal), done, fail);
    }
  };
  return <>
    {receipt ? <p role="status" className="p-3">{receipt}</p> : null}
    <SelectionDock visible={selected.size > 0} label="Selected actors" count={`${selected.size} actors selected`}>
      <Button variant="secondary" onClick={onClear}>Clear selection</Button>
      <Button variant="secondary" onClick={() => { setValues({}); action.setError(''); setMode('edit'); }}>Edit selected actors</Button>
      <Button disabled={selected.size < 2} onClick={startMerge}>Merge selected actors</Button>
    </SelectionDock>
    <ModalFrame isOpen={mode !== null} onOpenChange={open => { if (!open && !action.busy) setMode(null); }} width="form" label={mode === 'merge' ? 'Merge selected actors' : 'Edit selected actors'}>
      <form className="flex min-w-0 flex-col gap-4 p-5" onSubmit={event => { event.preventDefault(); save(); }}>
        <h2 className="text-title-2-medium">{mode === 'merge' ? 'Merge selected actors' : 'Edit selected actors'}</h2>
        <p>{items.filter(item => selected.has(item.entity_id || 0)).map(item => item.k).join(', ')}</p>
        {mode === 'edit' ? <>
          <p>Only checked fields are applied to every selected actor. An empty value clears that field.</p>
          {ACTOR_FIELDS.filter(([key]) => key !== 'stashdb_url').map(([key, label]) => <div key={key} className="flex flex-col gap-2">
            <Checkbox isSelected={key in values} onChange={checked => setValues(previous => {
              const next = { ...previous }; if (checked) next[key] = ''; else delete next[key]; return next;
            })}>{label}</Checkbox>
            {key in values ? key === 'gender' ? <Select aria-label="Gender" selectedKey={values.gender || 'UNKNOWN'}
              onSelectionChange={value => setValues(previous => ({ ...previous, gender: String(value) }))}>
              {ACTOR_GENDERS.map(([value, text]) => <SelectItem key={value} id={value} textValue={text}>{text}</SelectItem>)}
            </Select> : <Input label={label} value={values[key]} onChange={value => setValues(previous => ({ ...previous, [key]: value }))}
              type={key === 'birth_date' ? 'date' : key === 'height' || key.startsWith('career_') ? 'number' : 'text'} /> : null}
          </div>)}
        </> : preview ? <>
          <p>Actor name to keep</p>
          <Select aria-label="Actor name to keep" selectedKey={target} onSelectionChange={value => setTarget(String(value))}>
            {preview.actors.map(actor => <SelectItem key={actor.id} id={String(actor.id)} textValue={actor.name}>{actor.name}</SelectItem>)}
          </Select>
          <p>A backup is saved before merging. Scenes, aliases and source links are combined. The actor with the most scenes retains its ID.</p>
          {preview.conflicts.length ? <p role="alert">Conflicting source identities; review separately.</p> :
            <Checkbox isSelected={confirmed} onChange={setConfirmed}>I confirm these actors are the same person.</Checkbox>}
        </> : <p>Loading actor details…</p>}
        {action.error ? <p role="alert">{action.error}</p> : null}
        <div className="flex justify-end gap-2">
          <Button type="button" variant="secondary" disabled={!!action.busy} onClick={() => setMode(null)}>Cancel</Button>
          <Button type="submit" disabled={mode === 'edit' ? !Object.keys(values).length : !preview || !!preview.conflicts.length || !confirmed} {...busyProps(!!action.busy)}>Apply changes</Button>
        </div>
      </form>
    </ModalFrame>
  </>;
}
