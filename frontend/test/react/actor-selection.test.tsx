/* 演员批量表单只提交选中字段，合并需要明确确认且阻止来源冲突。 */
import { expect, it, vi } from 'vitest';
import { ActorSelection } from '../../src/react/index/actor-selection';
import { PeopleGrid } from '../../src/react/index/index-people';
import { translate } from '../../src/i18n';
import { buttonNamed, click, fetchMock, mount, sentBody, settle, submit, type } from './render';

const items = [{ entity_id: 1, k: 'Alex', n: 2 }, { entity_id: 2, k: 'Alias', n: 1 }];

it('选择框切换演员而不打开资料页', async () => {
  const toggle = vi.fn(), openEntity = vi.fn();
  const host = await mount(<PeopleGrid kind="performers" items={items} layout="compact"
    props={{ personAvatar: () => ({ html: '', face: '' }), openEntity }} selection={{ picked: new Set([1]), toggle }} />);
  await click(host.querySelector('input[type=checkbox]'));
  expect(toggle).toHaveBeenCalledWith(1);
  expect(openEntity).not.toHaveBeenCalled();
});

it('共享编辑仅发送勾选的字段及所选演员', async () => {
  const fetcher = fetchMock(200, { ok: true, updated: 2 });
  vi.stubGlobal('fetch', fetcher);
  const onSaved = vi.fn();
  await mount(<ActorSelection items={items} selected={new Set([1, 2])} onClear={vi.fn()} onSaved={onSaved} />);
  await click(buttonNamed(translate('Edit selected actors')));
  const labels = [...document.querySelectorAll('label')];
  await click(labels.find(label => label.textContent === translate('Eye color'))?.querySelector('input'));
  await type(document.querySelector('input[type=text]'), 'blue');
  await submit(document.querySelector('form'));
  await settle();
  expect(sentBody(fetcher)).toEqual({ entity_ids: [1, 2], values: { eye_color: 'blue' } });
  expect(onSaved).toHaveBeenCalledOnce();
});

it('来源冲突时不允许确认合并', async () => {
  vi.stubGlobal('fetch', fetchMock(200, { actors: items.map(item => ({ id: item.entity_id, name: item.k, token: 'test' })), conflicts: ['stashdb:performer'] }));
  await mount(<ActorSelection items={items} selected={new Set([1, 2])} onClear={vi.fn()} onSaved={vi.fn()} />);
  await click(buttonNamed(translate('Merge selected actors'))); await settle();
  expect(document.querySelector('[role=alert]')?.textContent).toBe(translate('Conflicting source identities; review separately.'));
  expect((buttonNamed(translate('Apply changes')) as HTMLButtonElement).disabled).toBe(true);
  expect(document.querySelector('input[type=checkbox]')).toBeNull();
});
