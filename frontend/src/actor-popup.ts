/* 演员资料浮层的应用级入口；内嵌页面继续使用完整资料页。 */
import { appSettingsStore } from './appearance/settings';

type ActorPopup = { href: string } | null;
let current: ActorPopup = null;
const listeners = new Set<() => void>();
export const actorPopupSnapshot = () => current;
export const subscribeActorPopup = (listener: () => void) => { listeners.add(listener); return () => { listeners.delete(listener); }; };
export function closeActorPopup(): void { current = null; listeners.forEach(listener => listener()); }
export function openActorPopup(path: string): boolean {
  if (window.parent !== window || !appSettingsStore().value.actorPopup) return false;
  const url = new URL(path, location.href);
  if (url.origin !== location.origin || !/^\/performers\/.+/.test(url.pathname)) return false;
  url.searchParams.set('actor_popup', '1');
  current = { href: url.pathname + url.search + url.hash };
  listeners.forEach(listener => listener());
  return true;
}
if (window.parent !== window && new URLSearchParams(location.search).get('actor_popup') === '1') {
  document.documentElement.dataset.actorPopup = 'true';
}
