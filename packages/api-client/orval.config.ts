import { defineConfig } from 'orval';

/**
 * Gera tipos, hooks do TanStack Query e handlers do MSW a partir do OpenAPI.
 *
 *   pnpm api:generate      (na raiz: gera o schema no Django e roda o orval)
 *
 * Toda requisição passa por `apiFetch` (src/fetcher.ts), onde ficam a URL
 * base, a autenticação (sessão na web, JWT no mobile) e o tratamento de erro.
 */
export default defineConfig({
  copa: {
    input: {
      target: './openapi.yaml',
    },
    output: {
      mode: 'tags-split',
      target: './src/generated/endpoints',
      schemas: './src/generated/model',
      client: 'react-query',
      httpClient: 'fetch',
      clean: true,
      mock: {
        // faker gera dados fictícios a partir dos schemas; msw os serve
        // como respostas da API durante o desenvolvimento e nos testes.
        generators: [{ type: 'msw' }, { type: 'faker' }],
        indexMockFiles: true,
      },
      override: {
        mutator: {
          path: './src/fetcher.ts',
          name: 'apiFetch',
        },
        fetch: {
          // Os hooks devolvem o corpo da resposta; erros HTTP viram ApiError.
          includeHttpResponseReturnType: false,
        },
        query: {
          useQuery: true,
          useInfinite: false,
          signal: true,
        },
      },
    },
  },
});
