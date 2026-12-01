import { useState } from 'react';
import { MultiChoiceMenu } from './multi-choice-menu';
import { countryName } from '../../core/countries';

export const ACTOR_TRAITS = [
  ['ethnicity', '族裔'], ['eye_color', '眼睛颜色'], ['hair_color', '发色'], ['nationality', '国籍'],
  ['measurements', '三围'], ['breast_type', '胸部类型'], ['height', '身高'],
] as const;
export interface ActorTraitRow { name: string; trait?: string; dimension?: string; score?: number; peach_items?: number }
export type ActorTraitGroups = Record<string, ActorTraitRow[]>;

export const actorTraitName = (row: ActorTraitRow): string => row.trait === 'nationality' || row.dimension === '国籍'
  ? countryName(row.name) : row.name;

/** 每种维度保留二十项，筛选后合并仍能得到完整的前二十名。 */
export function selectedActorTraits(groups: ActorTraitGroups | undefined, fallback: ActorTraitRow[], selected: string[]): ActorTraitRow[] {
  const rows = groups ? selected.flatMap(key => groups[key] || []) : fallback.filter(row => {
    const key = row.trait || ACTOR_TRAITS.find(([, label]) => label === row.dimension)?.[0];
    return selected.length > 0 && (!key || selected.includes(key));
  });
  return [...rows].sort((a, b) => (b.score || 0) - (a.score || 0)
    || String(a.dimension).localeCompare(String(b.dimension)) || a.name.localeCompare(b.name)).slice(0, 20);
}

export function useActorTraits(scope: 'taste' | 'statistics') {
  const key = `peach.actor-traits.${scope}.v1`;
  const [selected, setSelected] = useState<string[]>(() => {
    try {
      const saved: unknown = JSON.parse(localStorage.getItem(key) || 'null');
      if (Array.isArray(saved)) return ACTOR_TRAITS.map(([id]) => id).filter(id => saved.includes(id));
    } catch { /* 存储受限时使用全部维度。 */ }
    return ACTOR_TRAITS.map(([id]) => id);
  });
  return [selected, (keys: Iterable<string>) => {
    const values = new Set(keys);
    const next = ACTOR_TRAITS.map(([id]) => id).filter(id => values.has(id));
    setSelected(next);
    try { localStorage.setItem(key, JSON.stringify(next)) } catch { /* 当前页面保留选择。 */ }
  }] as const;
}

export function ActorTraitFilter({ selected, onChange }: { selected: string[]; onChange(keys: Iterable<string>): void }) {
  return <MultiChoiceMenu label="演员特征" symbol="user-round" selected={selected} onChange={onChange}
    options={ACTOR_TRAITS.map(([id, label]) => ({ id, label }))} />;
}
