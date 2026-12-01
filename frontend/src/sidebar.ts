/* 侧栏默认入口及其顺序。首页之后先是关注——它是每天有新东西的那一屏；JAV 是主库最常用的
   浏览模式，排在三个索引（艺人、标签、厂牌）前面；已标记是回头找，管理垫底。播放列表和沉浸模式默认不在：
   两者都是从一条作品或一个索引里发起的动作，常驻一格换来的是每次都要跳过它。要它们的人在设置里加回来，
   键仍在壳的 `NAV_CATALOG` 里。两份清单与 `src/peach/web_settings.py` 的同名常量逐字比对（test_web_settings.py）。 */
export const DEFAULT_SIDEBAR_ORDER: readonly string[] = ['', 'follow', 'jav', 'performers', 'tags', 'studios', 'flagged', 'favorites', 'stats', 'taste', 'manage'];
export const OPTIONAL_SIDEBAR_KEYS: readonly string[] = ['playlists', 'immerse', 'review', 'data-cleanup', 'trash', 'follow-manage', 'quality'];
const KNOWN_SIDEBAR_KEYS = new Set([...DEFAULT_SIDEBAR_ORDER, ...OPTIONAL_SIDEBAR_KEYS]);
/* 垃圾文件与重复文件两页并进了数据管理，存过的旧键换成它。 */
const sidebarKeyAlias = (key: string) => (key === 'ads' || key === 'dupes' ? 'data-cleanup' : key);

/** 本机或数据库里读到的侧栏顺序：认旧键、去重、丢掉这一版没有的入口；一项不剩时回到默认顺序。 */
export function normalizeSidebarOrder(value: unknown): string[] {
  const keys = Array.isArray(value) ? value.filter((key): key is string => typeof key === 'string') : [];
  const order = [...new Set(keys.map(sidebarKeyAlias))].filter((key) => KNOWN_SIDEBAR_KEYS.has(key));
  return order.length ? order : [...DEFAULT_SIDEBAR_ORDER];
}

/** 首次启用独立统计与口味入口，保留其余导航的相对顺序。 */
export function migrateInsightNavigation(value: unknown): string[] {
  const order = normalizeSidebarOrder(value).filter(key => key !== 'stats' && key !== 'taste');
  const index = order.indexOf(order.includes('favorites') ? 'favorites' : 'flagged');
  order.splice(index < 0 ? order.length : index + 1, 0, 'stats', 'taste');
  return order;
}

export function migrateFavoritesNavigation(value: unknown): string[] {
  const order = normalizeSidebarOrder(value);
  if (!order.includes('favorites')) {
    const index = order.indexOf('flagged');
    order.splice(index < 0 ? order.length : index + 1, 0, 'favorites');
  }
  return order;
}

/** 侧栏筛选属于当前地址对应的内容集合；其余页面的侧栏只有导航。 */
export function sidebarHasCatalogContent(path: string): boolean {
  return ['/', '/unseen', '/watch-later', '/flagged', '/trash', '/junk-files'].includes(path)
    || /^\/assets\//.test(path)
    || /^\/(performers|studios|creators|series|agencies|tags)\/.+/.test(path);
}

/** 一条内容的同名标签只计一次。调用者传入当前实际展示的媒体。 */
export function sidebarTagCounts(items: { tags?: string[] }[]): [string, number][] {
  const counts = new Map<string, number>();
  for (const item of items) {
    for (const tag of new Set(item.tags || [])) counts.set(tag, (counts.get(tag) || 0) + 1);
  }
  return [...counts].sort((a, b) => b[1] - a[1]).slice(0, 30);
}
