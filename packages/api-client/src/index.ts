/**
 * Cliente da API Copa AMVI.
 *
 *   import { configureApiClient, useMatchesList, type Match } from '@copa/api-client';
 *
 * Hooks, funções e tipos vêm de `src/generated` (orval). Para regenerar
 * depois de mudar a API no Django: `pnpm api:generate` na raiz.
 */
export * from './fetcher';
export * from './generated/endpoints';
export * from './generated/model';
