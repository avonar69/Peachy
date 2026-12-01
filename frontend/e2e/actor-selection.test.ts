import assert from 'node:assert/strict';
import { after, before, describe, it } from 'node:test';
import type { Browser } from 'playwright-core';
import { launch, layout, settle, visit, VIEWPORTS } from './harness.ts';

describe('演员名册多选', () => {
  let browser: Browser;
  before(async () => { browser = await launch(); });
  after(async () => { await browser?.close(); });
  for (const viewport of VIEWPORTS) it(`${viewport.name}：选择、共享编辑与合并确认`, { timeout: 60_000 }, async () => {
    const opened = await visit(browser, '/performers', viewport, page => page.addInitScript(() => localStorage.setItem('peach.language', 'en')));
    const { page } = opened;
    const items = [{ entity_id: 1001, k: 'Alex Example', n: 2 }, { entity_id: 1002, k: 'Alias Example', n: 1 }];
    try {
      await page.route('**/api/index?*', route => route.fulfill({ json: { items, has_more: false } }));
      await page.route('**/api/actor-merge?*', route => route.fulfill({ json: {
        actors: items.map(item => ({ id: item.entity_id, name: item.k, scenes: item.n, token: 'fixture' })), conflicts: [],
      } }));
      await page.reload(); await settle(page);
      await page.getByRole('button', { name: 'Select actors', exact: true }).click();
      await page.locator('label').filter({ has: page.getByRole('checkbox', { name: 'Select Alex Example', exact: true }) }).click();
      await page.locator('label').filter({ has: page.getByRole('checkbox', { name: 'Select Alias Example', exact: true }) }).click();
      await page.getByRole('button', { name: 'Edit selected actors', exact: true }).click();
      const dialog = page.getByRole('dialog');
      await dialog.getByText('Only checked fields are applied to every selected actor. An empty value clears that field.', { exact: true }).waitFor();
      assert.equal(await dialog.getByRole('button', { name: 'Apply changes', exact: true }).isDisabled(), true);
      const editGeometry = await layout(page);
      assert.ok(editGeometry.scrollWidth <= editGeometry.viewportWidth, JSON.stringify(editGeometry));
      await page.screenshot({ path: `../build/actor-selection-edit-${viewport.name}.png`, fullPage: true });
      await dialog.getByRole('button', { name: 'Cancel', exact: true }).click();
      await page.getByRole('button', { name: 'Merge selected actors', exact: true }).click();
      await dialog.getByRole('checkbox', { name: 'I confirm these actors are the same person.', exact: true }).waitFor();
      assert.equal(await dialog.getByRole('button', { name: 'Apply changes', exact: true }).isDisabled(), true);
      const mergeGeometry = await layout(page);
      assert.ok(mergeGeometry.scrollWidth <= mergeGeometry.viewportWidth, JSON.stringify(mergeGeometry));
      await page.screenshot({ path: `../build/actor-selection-merge-${viewport.name}.png`, fullPage: true });
      await dialog.getByRole('button', { name: 'Cancel', exact: true }).click();
    } finally { await opened.close(); }
  });
});
