import assert from 'node:assert/strict';
import { after, before, describe, it } from 'node:test';
import type { Browser } from 'playwright-core';
import { launch, layout, visit, VIEWPORTS } from './harness.ts';

describe('演员地址冲突合并', () => {
  let browser: Browser;
  before(async () => { browser = await launch(); });
  after(async () => { await browser.close(); });
  for (const viewport of VIEWPORTS) it(`${viewport.name}：合并入口与取消保留草稿`, async () => {
    const opened = await visit(browser, '/', viewport, page => page.addInitScript(() => localStorage.setItem('peach.language', 'en')));
    const { page } = opened;
    try {
      await page.route(/\/api\/entity\?/, route => route.fulfill({ json: {
        id: 90101, kind: 'performer', canonical_name: 'Local Actor', aliases: [], user_aliases: [], asset_count: 2,
        tags: [], related_performers: [], links: [], metadata: {}, entry_links: [], actor_details: {},
      } }));
      await page.route(url => ['/api/items', '/api/photos'].includes(url.pathname), route => route.fulfill({ json: { items: [], total: 0, sets: [], has_more: false } }));
      await page.route('**/api/actor-details', route => route.fulfill({ status: 400, json: {
        error: 'actor details invalid', message: 'This StashDB performer is already linked to Existing Actor.',
        conflicting_actor: { id: 90102, name: 'Existing Actor' },
      } }));
      await page.route('**/api/actor-merge?*', route => route.fulfill({ json: {
        actors: [{ id: 90101, name: 'Local Actor', scenes: 2, token: 'local' }, { id: 90102, name: 'Existing Actor', scenes: 3, token: 'existing' }], conflicts: [],
      } }));
      await page.goto(new URL('/performers/Local%20Actor', page.url()).href);
      await page.getByRole('button', { name: 'Edit actor info', exact: true }).click();
      const url = 'https://stashdb.org/performers/22222222-2222-4222-8222-222222222222';
      await page.getByLabel('StashDB URL', { exact: true }).fill(url);
      await page.getByRole('button', { name: 'Save actor info', exact: true }).click();
      await page.getByRole('button', { name: 'Merge duplicate actors', exact: true }).click();
      const dialog = page.getByRole('dialog', { name: 'Merge selected actors', exact: true });
      await dialog.getByText('Existing Actor · 3', { exact: true }).waitFor();
      assert.equal(await dialog.getByRole('button', { name: 'Apply changes', exact: true }).isDisabled(), true);
      const geometry = await layout(page);
      assert.ok(geometry.scrollWidth <= geometry.viewportWidth, JSON.stringify(geometry));
      await page.screenshot({ path: `../build/actor-url-conflict-${viewport.name}.png`, fullPage: true });
      await dialog.getByRole('button', { name: 'Cancel', exact: true }).click();
      assert.equal(await page.getByLabel('StashDB URL', { exact: true }).inputValue(), url);
      assert.deepEqual(opened.problems.filter(problem => problem.startsWith('pageerror')), []);
    } finally { await opened.close(); }
  });
});
