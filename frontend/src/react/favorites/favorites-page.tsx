/* 收藏演员与已记录次数的作品共用现有收藏资料和馆藏网格。 */
import { entityPath } from '@peach/legacy/core';
import { useShortcuts, type Favorite } from '../library-shortcuts/library-shortcuts';
import { CatalogGridPage } from '../catalog-grid/catalog-grid-page';
import type { ShellActions } from '../router/shell-actions';
import { appSettingsStore } from '../../appearance/settings';
import { Page } from '../components/page';
import { useHorizontalScroller } from '../components/use-horizontal-scroller';

function FavoriteStrip({ kind, rows, pending, openEntity }: {
  kind: 'performer' | 'studio'; rows: Favorite[]; pending: boolean; openEntity: ShellActions['openEntity'];
}) {
  const scroll = useHorizontalScroller<HTMLDivElement>();
  const title = kind === 'performer' ? 'Favorite actors' : 'Favorite studios';
  return <section aria-label={title} className="flex min-w-0 flex-col gap-3">
    <h2 className="text-title-2-medium">{title}</h2>
    {!rows.length && !pending ? <p>{kind === 'performer'
      ? 'Use the star on an actor profile to add favorites.'
      : 'Use the star on a studio profile to add favorites.'}</p> : null}
    <div ref={scroll} data-favorite-strip={kind} role="group" aria-label={title} tabIndex={0}
      className="flex min-w-0 gap-4 overflow-x-auto pb-2 outline-none focus-visible:ring-2 focus-visible:ring-border-focus-ring">
      {rows.map(item => <a key={item.key} href={entityPath(kind, item.name, item.entity_id)}
        onClick={event => { if (event.button === 0 && !event.ctrlKey && !event.metaKey && !event.shiftKey && !event.altKey) {
          event.preventDefault(); openEntity(kind, item.name);
        } }} className="flex w-24 shrink-0 flex-col items-center gap-2 text-center text-body-medium">
        <span aria-hidden="true" className="relative inline-grid size-20 place-items-center overflow-hidden rounded-full bg-background-secondary-default text-title-1-medium">
          {item.name.slice(0, 1)}
          {item.image_url ? <img src={item.image_url} alt="" loading="lazy"
            className={`absolute inset-0 size-full ${kind === 'studio' ? 'object-contain p-2' : 'object-cover'}`}
            onError={event => { event.currentTarget.hidden = true; }} /> : null}
        </span><span className="w-full break-words">{item.name}</span>
      </a>)}
    </div>
  </section>;
}

export function FavoritesPage({ grid, openEntity }: Pick<ShellActions, 'grid' | 'openEntity'>) {
  const shortcuts = useShortcuts();
  const favorites = [...(shortcuts.data?.favorites || [])].reverse();
  const settings = appSettingsStore().value;
  return <Page>
    <h1 className="text-title-1-medium">Favorites</h1>
    {shortcuts.isError ? <p role="alert">Could not load favorites.</p> : null}
    {(['performer', 'studio'] as const).map(kind => <FavoriteStrip key={kind} kind={kind}
      rows={favorites.filter(item => item.kind === kind)} pending={shortcuts.isPending} openEntity={openEntity} />)}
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
