'use client';

import { isApiError, useMatchesList } from '@copa/api-client';

const dateFormat = new Intl.DateTimeFormat('pt-BR', {
  dateStyle: 'short',
  timeStyle: 'short',
  timeZone: 'America/Fortaleza',
});

/**
 * Lista provisória que prova a integração web → API (critério de pronto da
 * Fase 0). Será substituída pelas telas do portal na Fase 1.
 */
export function MatchList() {
  const { data, isPending, error } = useMatchesList({ page: 1 });

  if (isPending) return <p className="text-zinc-500">Carregando jogos…</p>;
  if (error) {
    const detail = isApiError(error) ? `status ${error.status}` : error.message;
    return <p className="text-red-600">Não foi possível carregar os jogos ({detail}).</p>;
  }
  if (data.results.length === 0) return <p className="text-zinc-500">Nenhum jogo cadastrado.</p>;

  return (
    <ul className="divide-y divide-zinc-200 dark:divide-zinc-800">
      {data.results.map((match) => (
        <li key={match.id} className="flex items-center justify-between gap-4 py-3">
          <span className="font-medium">
            {match.home_team} {match.home_score ?? 0} × {match.away_score ?? 0} {match.away_team}
          </span>
          <time className="text-sm text-zinc-500" dateTime={match.scheduled_at}>
            {dateFormat.format(new Date(match.scheduled_at))}
          </time>
        </li>
      ))}
    </ul>
  );
}
