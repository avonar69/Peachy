import assert from 'node:assert/strict';
import { before, after, describe, it } from 'node:test';
import type { Browser } from 'playwright-core';
import { launch, layout, settle, visit, VIEWPORTS } from './harness.ts';

describe('收藏与演员资料浮层', () => {
  let browser: Browser;
  before(async () => { browser = await launch(); });
  after(async () => { await browser.close(); });
  for (const viewport of VIEWPORTS) it(`${viewport.name}：收藏顺序、演员浮层与原页面`, async () => {
    const opened = await visit(browser, '/', viewport, page => page.addInitScript(() => {
      localStorage.setItem('peach.language', 'en');
      localStorage.setItem('peach.settings.v1', JSON.stringify({ actorPopup: true, detailAutoplay: false }));
    }));
    const { page } = opened;
    const queries: string[] = [];
    try {
      await page.route('**/performers/90101?actor_popup=1', async route => {
        const url = new URL(route.request().url());
        url.pathname = '/performers/Example%20Actor';
        await route.fulfill({ response: await route.fetch({ url: url.href }) });
      });
      await page.route('**/api/library-shortcuts', route => route.fulfill({ json: { filters: [], favorites: [
        { key: 'actor:90101', kind: 'performer', entity_id: 90101, name: 'Example Actor' },
      ] } }));
      await page.route('**/api/items?*', route => { queries.push(route.request().url()); return route.fulfill({ json: { items: [], total: 0, has_more: false } }); });
      await page.route(/\/api\/entity\?/, route => route.fulfill({ json: { id: 90101, kind: 'performer', canonical_name: 'Example Actor',
        aliases: [], user_aliases: [], asset_count: 2, tags: [], related_performers: [], links: [], metadata: {}, entry_links: [], actor_details: {},
      } }));
      await page.route('**/api/photos?*', route => route.fulfill({ json: { items: [], sets: [], total: 0, has_more: false } }));
      await page.goto(new URL('/favorites', page.url()).href); await settle(page);
      await page.getByRole('heading', { name: 'Favorites', exact: true }).waitFor();
      const actor = page.getByRole('region', { name: 'Favorite actors', exact: true }).getByRole('link', { name: 'Example Actor', exact: true });
      await actor.waitFor();
      assert.ok(queries.some(url => { const p = new URL(url).searchParams; return p.get('state') === 'orgasm' && p.get('sort') === 'o' && p.get('dir') === 'desc'; }));
      const original = page.url();
      await actor.evaluate(element => { element.dataset.popupReturnMarker = 'kept'; });
      await actor.scrollIntoViewIfNeeded();
      const originalScroll = await page.evaluate(() => window.scrollY);
      await actor.click();
      const dialog = page.getByRole('dialog', { name: 'Actor profile', exact: true });
      await dialog.waitFor();
      const profile = page.frameLocator('iframe[data-actor-popup-frame]');
      await profile.locator('[data-entity-title] h2').waitFor();
      assert.equal(await profile.locator('[data-entity-title] h2').innerText(), 'Example Actor');
      assert.equal(await page.locator('iframe[data-actor-popup-frame]').getAttribute('title'), 'Actor profile');
      assert.equal(page.url(), original);
      const geometry = await layout(page); assert.ok(geometry.scrollWidth <= geometry.viewportWidth, JSON.stringify(geometry));
      await page.screenshot({ path: `../build/favorites-popup-${viewport.name}.png`, fullPage: true });
      await dialog.getByRole('button', { name: 'Close', exact: true }).click();
      await dialog.waitFor({ state: 'detached' });
      await actor.waitFor(); assert.equal(page.url(), original);
      assert.equal(await actor.getAttribute('data-popup-return-marker'), 'kept');
      await page.waitForFunction(value => Math.abs(window.scrollY - value) < 2, originalScroll);
    } catch (error) {
      console.log('Actor popup diagnostics', JSON.stringify({ problems: opened.problems, frames: await Promise.all(page.frames().map(async frame => ({
        url: frame.url(), text: await frame.locator('body').innerText().then(text => text.slice(0, 1000)).catch(() => ''),
      }))) }));
      await page.screenshot({ path: `../build/favorites-popup-failed-${viewport.name}.png`, fullPage: true });
      throw error;
    } finally { await opened.close(); }
  });
});
