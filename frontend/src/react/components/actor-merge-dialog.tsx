/* 明确选择的演员共用合并预览、证据令牌、备份与确认。 */
import { useEffect, useState } from 'react';
import { Button } from '@/components/base/buttons/button';
import { Checkbox } from '@/components/base/checkbox/checkbox';
import { Select, SelectItem } from '@/components/base/select/select';
import { apiGet, apiSend } from '../../api';
import { useAction, busyProps } from '../settings/use-action';
import { ModalFrame } from './modal-frame';
import { queryClient } from '../query';
import { registerEntityLink } from '../../core/entity-links';

type MergeActor = { id: number; name: string; token: string; scenes: number };
type Preview = { actors: MergeActor[]; conflicts: string[] };
export type ActorMergeResult = { id: number; name: string };

export function ActorMergeDialog({ ids, onClose, onMerged, note }: {
  ids: number[]; onClose(): void; onMerged(result: ActorMergeResult): void; note?: string;
}) {
  const [preview, setPreview] = useState<Preview | null>(null);
  const [target, setTarget] = useState('');
  const [confirmed, setConfirmed] = useState(false);
  const action = useAction();
  const key = ids.join(',');
  useEffect(() => {
    void action.run('preview', signal => apiGet<Preview>(`/api/actor-merge?mode=selected&actor_ids=${key}`, signal), data => {
      setPreview(data); setTarget(String(data.actors[0].id));
    });
  }, [key]);
  const save = () => {
    if (!preview || !confirmed || preview.conflicts.length) return;
    void action.run('save', signal => apiSend<ActorMergeResult>('/api/actor-merge', {
      action: 'selected', actor_id: Number(target),
      merge_ids: preview.actors.filter(actor => actor.id !== Number(target)).map(actor => actor.id),
      name: preview.actors.find(actor => actor.id === Number(target))?.name, confirmed: true,
      expected: Object.fromEntries(preview.actors.map(actor => [String(actor.id), actor.token])),
    }, 'POST', signal), result => {
      for (const actor of preview.actors) registerEntityLink('performer', actor.name, result.id);
      registerEntityLink('performer', result.name, result.id);
      void queryClient.invalidateQueries({ refetchType: 'none' });
      onMerged(result);
    });
  };
  return <ModalFrame isOpen onOpenChange={open => { if (!open && action.busy !== 'save') onClose(); }} width="form" label="Merge selected actors">
    <form className="flex min-w-0 flex-col gap-4 p-5" onSubmit={event => { event.preventDefault(); save(); }}>
      <h2 className="text-title-2-medium">Merge selected actors</h2>
      {note ? <p>{note}</p> : null}
      {preview ? <>
        <ul>{preview.actors.map(actor => <li key={actor.id}>{actor.name} · {actor.scenes}</li>)}</ul>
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
        <Button type="button" variant="secondary" disabled={action.busy === 'save'} onClick={onClose}>Cancel</Button>
        <Button type="submit" disabled={!preview || !!preview.conflicts.length || !confirmed} {...busyProps(!!action.busy)}>Apply changes</Button>
      </div>
    </form>
  </ModalFrame>;
}
