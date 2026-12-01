import { afterEach, expect, it } from 'vitest';
import { ActorPopup } from '../../src/react/components/actor-popup';
import { actorPopupSnapshot, closeActorPopup, openActorPopup } from '../../src/actor-popup';
import { appSettingsStore } from '../../src/appearance/settings';
import { click, mount, settle, buttonNamed } from './render';

afterEach(() => { closeActorPopup(); appSettingsStore().value.actorPopup = false; });

it('演员浮层只拦截普通左键，保留原生修饰键和右键菜单', async () => {
  appSettingsStore().value.actorPopup = true;
  await mount(<><ActorPopup /><a href="/performers/42">Actor</a></>);
  const link = document.querySelector('a')!;
  for (const options of [{ button: 1 }, { button: 2 }, { button: 0, ctrlKey: true }]) {
    const event = new MouseEvent('click', { ...options, bubbles: true, cancelable: true });
    link.dispatchEvent(event);
    expect(event.defaultPrevented).toBe(false);
    expect(actorPopupSnapshot()).toBeNull();
  }
  const context = new MouseEvent('contextmenu', { bubbles: true, cancelable: true });
  link.dispatchEvent(context); expect(context.defaultPrevented).toBe(false);
  await click(link); await settle();
  expect(document.querySelector('iframe')?.getAttribute('src')).toBe('/performers/42?actor_popup=1');
  await click(buttonNamed('Close')); await settle();
  expect(actorPopupSnapshot()).toBeNull();
});

it('关闭设置时及厂牌或外部地址继续正常导航', () => {
  appSettingsStore().value.actorPopup = false;
  expect(openActorPopup('/performers/42')).toBe(false);
  appSettingsStore().value.actorPopup = true;
  expect(openActorPopup('/studios/42')).toBe(false);
  expect(openActorPopup('https://example.com/performers/42')).toBe(false);
});
