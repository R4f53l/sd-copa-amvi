/**
 * Handlers do MSW com respostas fictícias para todos os endpoints.
 *
 * Use durante o desenvolvimento de uma tela cujo endpoint ainda não existe
 * no backend (fluxo "contrato primeiro") e nos testes:
 *
 *   import { handlers } from '@copa/api-client/mocks';
 *   import { setupWorker } from 'msw/browser';   // web
 *   import { setupServer } from 'msw/native';    // mobile
 *
 * Para sobrescrever uma resposta, importe o handler individual pelo grupo
 * (tag do OpenAPI) e coloque-o antes dos padrões:
 *
 *   import { getMatchesListMockHandler } from '@copa/api-client/mocks/matches';
 *   worker.use(getMatchesListMockHandler({ count: 0, results: [] }));
 *
 * Não importe este módulo no código de produção: ele traz o faker e o MSW.
 */
import * as groups from './generated/endpoints/index.msw';

/** Todos os handlers; novos grupos de endpoints entram automaticamente. */
export const handlers = Object.values(groups).flatMap((getGroupHandlers) => getGroupHandlers());
