# @copa/mobile

App iOS e Android (Expo, Expo Router).

```bash
cp .env.example .env.local   # ajuste EXPO_PUBLIC_API_URL
pnpm dev:mobile              # na raiz do monorepo; ou `pnpm start` nesta pasta
```

- **API:** URL definida em `EXPO_PUBLIC_API_URL`. No celular físico, use o IP da sua
  máquina na rede local e rode o Django com `python manage.py runserver 0.0.0.0:8000`.
  No emulador Android, `http://10.0.2.2:8000` aponta para o computador.
- **Dados:** use os hooks de `@copa/api-client` (gerados do OpenAPI). O cliente é
  configurado em `src/lib/api.ts`; a autenticação JWT entra com a tela de login (Fase 1).
- **Monorepo:** o `.npmrc` da raiz usa `node-linker=hoisted`, exigido pelo React
  Native. O React tem versão única no monorepo (`overrides` em `pnpm-workspace.yaml`);
  atualize-a junto com o SDK do Expo.
- **Ícones e splash** ainda são os do template do Expo; serão trocados pela identidade
  visual (design system, Dev 4).

A tela inicial atual é provisória (prova da integração com a API, Fase 0).
Veja o plano em [`docs/PLANO_V2.md`](../../docs/PLANO_V2.md).
