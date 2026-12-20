# @copa/web

Front-end web (Next.js, App Router) do portal público e do painel.

```bash
pnpm dev:web          # na raiz do monorepo; ou `pnpm dev` nesta pasta
```

- **API:** a web fala com o Django pela mesma origem. Em produção o Nginx envia
  `/api`, `/ws`, `/admin`, `/static` e `/media` ao Django; no desenvolvimento os
  rewrites de `next.config.ts` fazem isso (Django em `DJANGO_ORIGIN`, padrão
  `http://localhost:8000`). Por isso a autenticação usa a sessão do Django.
- **Dados:** use os hooks de `@copa/api-client` (gerados do OpenAPI). O cliente é
  configurado em `src/lib/api.ts`.
- **URLs com barra final** (`trailingSlash: true`), iguais às do Django, para que as
  páginas migradas mantenham os endereços atuais.

A página inicial atual é provisória (prova da integração com a API, Fase 0).
Veja o plano em [`docs/PLANO_V2.md`](../../docs/PLANO_V2.md).
