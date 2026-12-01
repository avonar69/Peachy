import { Children, type ReactNode } from 'react';

/** 每列十项，窄屏按排名依次排列。 */
export function RankingColumns({ children }: { children: ReactNode }) {
  const rows = Children.toArray(children).slice(0, 20);
  return <div className="inline-grid w-full min-w-0 gap-x-7 gap-y-2 sm:grid-cols-2">
    {[rows.slice(0, 10), rows.slice(10, 20)].filter(column => column.length).map((column, index) =>
      <ol key={index} start={index * 10 + 1} className="flex min-w-0 flex-col gap-2">{column}</ol>)}
  </div>;
}
