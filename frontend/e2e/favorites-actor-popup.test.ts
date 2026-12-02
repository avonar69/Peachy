import assert from 'node:assert/strict';
import { before, after, describe, it } from 'node:test';
import type { Browser } from 'playwright-core';
import { launch, layout, settle, visit, VIEWPORTS } from './harness.ts';

describe('收藏与演员资料浮层', () => {
  let browser: Browser;
  before(async () => { browser = await launch(); });
  after(async () => { await browser.close(); });
  for (const viewport of VIEWPORTS) it(`${viewport.name}：收藏滚轮、最新顺序和高潮计数列`, async () => {
    const opened = await visit(browser, '/', viewport, page => page.addInitScript(() => {
      localStorage.setItem('peach.language', 'en');
      localStorage.setItem('peach.catalog-view.v1', 'list');
    }));
    const { page } = opened;
    const queries: URL[] = [];
    try {
      const favorites = Array.from({ length: 20 }, (_, index) => [
        { key: `actor:${index}`, kind: 'performer', entity_id: 90101 + index, name: `Actor ${index + 1}`, image_url: '/peach-logo.png' },
        { key: `studio:${index}`, kind: 'studio', entity_id: 90201 + index, name: `Studio ${index + 1}`, image_url: '/peach-logo.png' },
      ]).flat();
      await page.route('**/api/library-shortcuts', route => route.fulfill({ json: { filters: [], favorites } }));
      await page.route('**/api/items?*', route => {
        queries.push(new URL(route.request().url()));
        return route.fulfill({ json: { items: [{ id: 1, name: 'Counted scene', duration: 120, size: 1024,
          has_thumb: true, has_cover: true, o_count: 7, play_count: 99 }], total: 1 } });
      });
      await page.goto(new URL('/favorites', page.url()).href); await settle(page);
      for (const [kind, label] of [['performer', 'Actor'], ['studio', 'Studio']] as const) {
        const strip = page.locator(`[data-favorite-strip="${kind}"]`);
        await strip.locator('a').nth(19).waitFor({ state: 'attached' });
        assert.deepEqual(await strip.locator('a > span:last-child').allTextContents(), Array.from({ length: 20 }, (_, i) => `${label} ${20 - i}`));
        assert.equal(await strip.locator('a').first().getAttribute('href'), `/${kind === 'performer' ? 'performers' : 'studios'}/${kind === 'performer' ? 90120 : 90220}`);
        const portrait = await strip.locator('a > span').first().boundingBox();
        assert.equal(portrait?.width, 80); assert.equal(portrait?.height, 80);
        await strip.scrollIntoViewIfNeeded(); await strip.hover();
        const scrollY = await page.evaluate(() => window.scrollY);
        await page.mouse.wheel(0, 420);
        await page.waitForFunction(kind => document.querySelector(`[data-favorite-strip="${kind}"]`)!.scrollLeft > 100, kind);
        assert.ok(Math.abs(await page.evaluate(() => window.scrollY) - scrollY) < 2);
        await page.mouse.wheel(0, -420);
        await page.waitForFunction(kind => document.querySelector(`[data-favorite-strip="${kind}"]`)!.scrollLeft < 2, kind);
      }
      const header = page.getByRole('columnheader', { name: 'Orgasm Count', exact: true });
      if (!viewport.mobile) {
        await header.waitFor();
        assert.ok(await header.evaluate(element => element.scrollWidth <= element.clientWidth));
      }
      const row = page.getByRole('row').filter({ has: page.getByRole('link', { name: 'Counted scene', exact: true }) });
      assert.equal(await row.locator('td').last().textContent(), '7');
      if (viewport.mobile) assert.match(await row.locator('[data-list-mobile-metrics]').innerText(), /Orgasm Count: 7/);
      const count = queries.length;
      await Promise.all([page.waitForResponse(reply => {
        const url = new URL(reply.url());
        return url.pathname === '/api/items' && url.searchParams.get('sort') === 'o';
      }), viewport.mobile ? page.locator('[data-catalog-view-mode="list"] select').first().selectOption('o', { force: true }) : header.click()]);
      assert.ok(queries.slice(count).some(url => url.searchParams.get('sort') === 'o' && ['asc', 'desc'].includes(url.searchParams.get('dir') || '')));
      const geometry = await layout(page);
      assert.ok(geometry.scrollWidth <= geometry.viewportWidth, JSON.stringify(geometry));
      await page.screenshot({ path: `../build/favorites-studios-${viewport.name}.png`, fullPage: true });
      await page.reload(); await settle(page);
      assert.equal(await page.locator('[data-favorite-strip="performer"] a > span:last-child').first().innerText(), 'Actor 20');
      assert.equal(await page.locator('[data-favorite-strip="studio"] a > span:last-child').first().innerText(), 'Studio 20');
    } finally { await opened.close(); }
  });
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
      await page.evaluate(() => {
        const stage = document.createElement('dialog');
        stage.dataset.popupLayerTest = '';
        const link = document.createElement('a');
        link.href = '/performers/90101'; link.textContent = 'Scene actor';
        stage.append(link); document.body.append(stage); stage.showModal();
      });
      const stage = page.locator('dialog[data-popup-layer-test]');
      await stage.getByRole('link', { name: 'Scene actor' }).click();
      await profile.locator('[data-entity-title] h2').waitFor();
      const frame = stage.locator('iframe[data-actor-popup-frame]');
      await frame.waitFor();
      assert.ok(await frame.evaluate(element => {
        const rect = element.getBoundingClientRect();
        return document.elementFromPoint(rect.x + rect.width / 2, rect.y + rect.height / 2) === element;
      }));
      await page.screenshot({ path: `../build/actor-popup-modal-${viewport.name}.png` });
      await stage.getByRole('button', { name: 'Close', exact: true }).click();
      await frame.waitFor({ state: 'detached' });
      assert.ok(await stage.evaluate((element: HTMLDialogElement) => element.open));
      await stage.getByRole('link', { name: 'Scene actor' }).click();
      await frame.waitFor();
      await stage.getByRole('button', { name: 'Close', exact: true }).click();
      await stage.evaluate((element: HTMLDialogElement) => { element.close(); element.remove(); });
    } catch (error) {
      console.log('Actor popup diagnostics', JSON.stringify({ problems: opened.problems, frames: await Promise.all(page.frames().map(async frame => ({
        url: frame.url(), text: await frame.locator('body').innerText().then(text => text.slice(0, 1000)).catch(() => ''),
      }))) }));
      await page.screenshot({ path: `../build/favorites-popup-failed-${viewport.name}.png`, fullPage: true });
      throw error;
    } finally { await opened.close(); }
  });
});
