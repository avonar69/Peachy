import assert from 'node:assert/strict';
import { after, before, describe, it } from 'node:test';
import type { Browser } from 'playwright-core';
import { launch, layout, settle, visit, VIEWPORTS } from './harness.ts';

describe('内部偏好与口味', () => {
  let browser: Browser;
  before(async () => { browser = await launch(); });
  after(async () => { await browser?.close(); });
  for (const viewport of VIEWPORTS) it(`${viewport.name}：默认页、性别跟随、排名与双栏`, { timeout: 60_000 }, async () => {
    const { page, problems } = await visit(browser, '/taste', viewport);
    const requests: string[] = [];
    try {
      await page.evaluate(() => localStorage.setItem('peach.actor-genders.v1', JSON.stringify(['FEMALE'])));
      await page.route('**/api/taste?*', route => {
        requests.push(route.request().url());
        return route.fulfill({ json: {
          summary: { peach_items: 18, peach_seconds: 7200 }, coverage: {}, sources: [], browsers: [],
          rankings: {
            watched_performers: [{ name: 'Actor A', entity_id: 11, play_count: 8, peach_items: 3 }],
            watched_studios: [{ name: 'Studio A', entity_id: 22, play_count: 7, peach_items: 2 }],
            watched_scenes: [{ name: 'Scene A', asset_id: 33, play_count: 6, peach_items: 1 }],
            rated_performers: [{ name: 'Actor A', entity_id: 11, average_stars: 4.5, rated_count: 2, peach_items: 2 }],
            rated_studios: [{ name: 'Studio A', entity_id: 22, average_stars: 3.5, rated_count: 4, peach_items: 4 }],
          },
          tastes: {
            actors: Array.from({ length: 20 }, (_, i) => ({ name: `Trait ${i + 1}`, dimension: '眼睛颜色', score: 20 - i, peach_items: 3 })),
            scenes: Array.from({ length: 20 }, (_, i) => ({ name: `Scene tag ${i + 1}`, score: 20 - i, peach_items: 2 })),
          },
        } });
      });
      await page.route('**/api/taste/refresh', route => route.fulfill({ json: { status: 'idle' } }));
      await page.reload(); await settle(page);
      assert.equal(await page.getByRole('tab', { name: 'Peach 内部', exact: true }).getAttribute('aria-selected'), 'true');
      assert.ok(requests.at(-1)?.includes('genders=FEMALE'));
      const toggle = page.getByRole('switch', { name: '跟随演员页面的性别筛选' });
      assert.equal(await toggle.isChecked(), true);
      const changed = page.waitForResponse(response => response.url().includes('/api/taste?') && !response.url().includes('genders='));
      await page.getByText('跟随演员页面的性别筛选', { exact: true }).click();
      await changed;
      await page.getByRole('tablist', { name: 'Peach 口味维度' }).getByRole('tab', { name: '厂牌', exact: true }).click();
      await page.getByRole('button', { name: /Studio A/ }).waitFor();
      await page.getByRole('tab', { name: '场景', exact: true }).click();
      assert.equal(await page.getByRole('link', { name: /Scene A/ }).getAttribute('href'), '/assets/33');
      await page.getByText('4.5 / 5', { exact: true }).waitFor();
      await page.getByRole('tablist', { name: '最高评分' }).getByRole('tab', { name: '厂牌', exact: true }).click();
      await page.getByText('3.5 / 5', { exact: true }).waitFor();
      const actors = page.getByRole('region', { name: '演员口味', exact: true });
      const scenes = page.getByRole('region', { name: '场景口味', exact: true });
      assert.equal(await actors.locator('li').count(), 20);
      assert.equal(await scenes.locator('li').count(), 20);
      assert.equal(await actors.locator('ol').first().locator('li').count(), 10);
      assert.match(await actors.locator('ol').nth(1).locator('li').first().innerText(), /11/);
      const first = await actors.boundingBox(), second = await scenes.boundingBox();
      assert.ok(first && second);
      if (viewport.mobile) assert.ok(second.y > first.y + first.height - 1);
      else assert.ok(second.x > first.x && Math.abs(second.y - first.y) < 2);
      const geometry = await layout(page);
      assert.ok(geometry.scrollWidth <= geometry.viewportWidth, JSON.stringify(geometry));
      await page.screenshot({ path: `../build/taste-interior-${viewport.name}.png`, fullPage: true });
      await page.reload(); await settle(page);
      assert.equal(await toggle.isChecked(), false);
      await page.evaluate(() => localStorage.setItem('peach.language', 'en'));
      await page.reload(); await settle(page);
      await page.getByRole('heading', { name: 'Taste', exact: true, level: 1 }).waitFor();
      const englishActors = page.getByRole('region', { name: 'Actor tastes', exact: true });
      const englishScenes = page.getByRole('region', { name: 'Scene tastes', exact: true });
      assert.match(await englishActors.innerText(), /Eye color/);
      assert.match(await englishActors.innerText(), /3 scenes/);
      assert.match(await englishScenes.innerText(), /2 scenes/);
      assert.doesNotMatch(await englishActors.innerText(), /[\u3400-\u9fff]/);
      assert.doesNotMatch(await englishScenes.innerText(), /[\u3400-\u9fff]/);
      await page.screenshot({ path: `../build/taste-interior-en-${viewport.name}.png`, fullPage: true });
      assert.deepEqual(problems, []);
    } finally { await page.context().close(); }
  });
  for (const viewport of VIEWPORTS) it(`${viewport.name}：侧栏独立页面不保留垃圾文件管理状态`, { timeout: 60_000 }, async () => {
    const opened = await visit(browser, '/junk-files', viewport);
    try {
      for (const [key, title] of [['stats', '统计'], ['taste', '口味']]) {
        await opened.page.locator(`[data-nav="${key}"]`).first().evaluate(element => (element as HTMLElement).click());
        await opened.page.getByRole('heading', { name: title, level: 1, exact: true }).waitFor();
        assert.equal(await opened.page.locator('[data-manage-title]').count(), 0);
      }
    } finally { await opened.close(); }
  });

  for (const viewport of VIEWPORTS) it(`${viewport.name}：全馆藏排行与最近看过默认页`, { timeout: 60_000 }, async () => {
    const opened = await visit(browser, '/stats', viewport, async page => {
      await page.route('**/api/stats', async route => {
        const response = await route.fetch();
        const data = await response.json();
        data.library_rankings = {
          actors: Array.from({ length: 20 }, (_, index) => ({ id: index + 1, name: `Actor ${index + 1}`, scenes: 30 - index, plays: index })),
          scenes: Array.from({ length: 20 }, (_, index) => ({ id: index + 1, name: `Scene ${index + 1}`, plays: 30 - index })),
        };
        await route.fulfill({ response, json: data });
      });
    });
    try {
      const { page } = opened;
      await page.getByRole('heading', { name: '统计', exact: true, level: 1 }).waitFor();
      assert.equal(await page.getByRole('tab', { name: '最近看过', exact: true }).getAttribute('aria-selected'), 'true');
      const actors = page.getByRole('region', { name: '演员馆藏排行' });
      assert.equal(await actors.locator('li').count(), 20);
      assert.match(await actors.locator('ol').nth(1).locator('li').first().innerText(), /11/);
      assert.equal(await page.getByRole('region', { name: '场景播放排行' }).locator('li').count(), 20);
      const geometry = await layout(page);
      assert.ok(geometry.scrollWidth <= geometry.viewportWidth, JSON.stringify(geometry));
      await page.screenshot({ path: `../build/statistics-rankings-${viewport.name}.png`, fullPage: true });
      assert.deepEqual(opened.problems, []);
    } finally { await opened.close(); }
  });
});
