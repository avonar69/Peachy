/* 收藏演员与已记录次数的作品共用现有收藏资料和馆藏网格。 */
import { entityPath } from '@peach/legacy/core';
import { useShortcuts } from '../library-shortcuts/library-shortcuts';
import { CatalogGridPage } from '../catalog-grid/catalog-grid-page';
import type { ShellActions } from '../router/shell-actions';
import { appSettingsStore } from '../../appearance/settings';
import { Page } from '../components/page';

export function FavoritesPage({ grid, openEntity }: Pick<ShellActions, 'grid' | 'openEntity'>) {
  const shortcuts = useShortcuts();
  const actors = (shortcuts.data?.favorites || []).filter(actor => actor.kind === 'performer');
  const settings = appSettingsStore().value;
  return <Page>
    <h1 className="text-title-1-medium">Favorites</h1>
    <section aria-label="Favorite actors" className="flex min-w-0 flex-col gap-3">
      <h2 className="text-title-2-medium">Favorite actors</h2>
      {shortcuts.isError ? <p role="alert">Could not load favorite actors.</p> : null}
      {!actors.length && !shortcuts.isPending ? <p>Use the star on an actor profile to add favorites.</p> : null}
      <div className="flex min-w-0 gap-4 overflow-x-auto pb-2">
        {actors.map(actor => <a key={actor.key} href={entityPath('performer', actor.name, actor.entity_id)}
          onClick={event => { if (event.button === 0 && !event.ctrlKey && !event.metaKey && !event.shiftKey && !event.altKey) {
            event.preventDefault(); openEntity('performer', actor.name);
          } }} className="flex w-24 shrink-0 flex-col items-center gap-2 text-center text-body-medium">
          <span aria-hidden="true" className="relative inline-grid size-20 place-items-center overflow-hidden rounded-full bg-background-secondary-default text-title-1-medium">
            {actor.name.slice(0, 1)}
            {actor.image_url ? <img src={actor.image_url} alt="" loading="lazy" className="absolute inset-0 size-full object-cover"
              onError={event => { event.currentTarget.hidden = true; }} /> : null}
          </span><span className="w-full break-words">{actor.name}</span>
        </a>)}
      </div>
    </section>
    <section aria-label="Recorded orgasms" className="flex min-w-0 flex-col gap-3">
      <h2 className="text-title-2-medium">Recorded orgasms</h2>
      <p className="text-body-2-regular text-text-secondary">Scenes ordered by recorded orgasm count, highest first.</p>
      <CatalogGridPage {...grid} mode="catalog" filters={{ state: 'orgasm', sort: 'o', dir: 'desc' }}
        layout={{ active: false, size: settings.homeLayout === 'big' ? 'big' : 'small', portrait: false, javImage: settings.javImage }}
        selected={new Set()} selectMode={false} seekSeconds={settings.seekSeconds} revision={0} batchSize={settings.batchSize}
        skeletonHtml={() => '<div role="status">Loading scenes…</div>'} wireDrag={() => {}} />
    </section>
  </Page>;
}
