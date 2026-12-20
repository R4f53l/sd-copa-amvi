# Copa AMVI

Sistema web do campeonato regional de futebol Copa AMVI, disputado por cidades do Piauí. Ele atende a dois públicos:

- **Painel administrativo**: administradores e mesários registram jogos e eventos (gols, cartões, substituições) em tempo real.
- **Portal público**: torcedores consultam resultados, classificação, estatísticas e lances ao vivo, sem login.

**Arquitetura:** o site e o painel são páginas renderizadas pelo Django (templates e formulários), com login por sessão. O tempo real usa WebSocket (Channels). Uma API REST (DRF + JWT) fica disponível para outros sistemas.

**Stack:** Python 3.12 · Django 6.1 · Django Channels · PostgreSQL · Django REST Framework · SimpleJWT · Redis (opcional)

---

## Status do projeto

### ✅ Já está pronto

- **Estrutura modular por domínio**: não existe um app monolítico. Cada contexto de negócio é um app independente dentro de `apps/`, com rotas próprias para as páginas (`urls.py`) e para a API (`api/urls.py`).
- **Configuração base** (`config/settings.py`):
  - Variáveis sensíveis lidas de `.env` via `django-environ`.
  - `AUTH_USER_MODEL = "accounts.User"`.
  - Site: templates do projeto em `templates/`, arquivos estáticos em `static/`, `django.contrib.humanize` e `messages` ativos, e URLs de login e logout definidas (`LOGIN_URL = "accounts:login"`).
  - E-mail configurado via `EMAIL_URL`: no desenvolvimento os e-mails são impressos no terminal; em produção usa SMTP. É o que a recuperação de senha vai usar.
  - Segurança para produção: `CSRF_TRUSTED_ORIGINS` e cookies seguros quando `DEBUG=False`.
  - DRF com autenticação JWT (para sistemas externos) e por sessão (para o JavaScript do próprio site), leitura pública e escrita autenticada, filtros, paginação e limite de requisições.
  - SimpleJWT: token de acesso de 30 min e refresh de 7 dias, renovado a cada uso.
  - Channels com Redis quando `REDIS_URL` está definido; senão, uma camada em memória.
  - Idiomas pt-BR (padrão) e inglês, fuso `America/Fortaleza` (Piauí) e CORS configurável.
- **ASGI** (`config/asgi.py`): recebe HTTP e WebSocket. O WebSocket usa a mesma sessão de login do site. As rotas de WebSocket vêm de `apps/matches/routing.py`, que ainda está vazio.
- **Rotas**: a raiz (`/`) é a página inicial pública, com o campeonato em andamento, jogos ao vivo, próximos jogos e últimos resultados. `/matches/` apresenta o calendário público a visitantes (com filtros por campeonato, cidade, rodada, situação e time) e as ferramentas do painel a usuários autenticados. Campeonatos e times têm páginas públicas de leitura; ações de administração exigem login e papel apropriado. A API está em `/api/v1/`, com login JWT, e a troca de idioma em `/i18n/setlang/`.
- **Tradução pt-BR completa** dos modelos: nomes, campos, opções, textos de ajuda e mensagens de validação (veja [Tradução](#tradução-i18n)).
- **Documentação OpenAPI 3** com Swagger UI e ReDoc (veja [Documentação da API](#documentação-da-api-swagger)).
- **Modelagem completa dos 4 domínios**, com migrations iniciais geradas (detalhes abaixo).
- **Catálogo de eventos inicial**: a migration `matches/0002` cadastra os tipos e papéis de evento da súmula (veja [Catálogo de eventos](#catálogo-de-eventos)).

- **Painel de jogos** (`/matches/`, opções administrativas para usuários autenticados):
  - calendário agrupado por campeonato e rodada, com filtros e paginação; administradores veem todos os jogos, mesários só os designados a eles;
  - cadastro e edição de jogos (só administradores), com validação de times do campeonato, mandante ≠ visitante e data dentro do período do campeonato;
  - escalação por time: entre 7 e 11 titulares, reservas, um capitão, números de camisa únicos e só jogadores com inscrição ativa;
  - súmula: registro de eventos com os campos de jogador conforme o tipo (autor, assistência, entra/sai…), cancelamento com motivo e **placar recalculado automaticamente**, incluindo a disputa de pênaltis;
  - as regras ficam em `apps/matches/services.py`, para a API reutilizar.
- **Contas**: login por sessão (`/accounts/login/`), recuperação e troca de senha, cadastro de mesários e painel "Minhas designações".
- **Cadastros** de times, jogadores, estádios, cidades e campeonatos (com inscrição de times e jogadores), com páginas públicas de leitura.
- **Django Admin** customizado em todos os apps (fieldsets, inlines, filtros), incluindo o `User` com papel e jogos designados.
- **Portal público**:
  - página do jogo com placar e lance a lance **atualizando sozinhos** (`static/js/live.js`), **player do YouTube** incorporado e **previsão do tempo** do estádio (API Open-Meteo);
  - **Central de Estatísticas** (`/matches/stats/`): artilharia, assistências e disciplina;
  - **página do time**: campanha, elenco, jogos e artilheiros;
  - seção "Ao vivo agora" na página inicial, também atualizada sozinha.
- **Municípios do IBGE**: `python manage.py import_ibge_cities` importa as cidades do Piauí (dados de governo).
- **Roteiro da demonstração** da apresentação final em [`docs/DEMO.md`](docs/DEMO.md).
- **Deploy em produção** com Nginx, HTTPS (Let's Encrypt), Daphne, PostgreSQL, Redis, backup diário do banco e health check em `/healthz/`. [Configuração do Docker Compose](docker-compose.prod.yml)
- **CI no GitHub Actions** (`.github/workflows/ci.yml`): ruff, testes em PostgreSQL, `check --deploy` e build da imagem Docker a cada PR.
- **Testes automatizados** de admin, permissões, cadastros, painel de jogos, estatísticas, atualização ao vivo e integrações externas (`python manage.py test apps`).

### 🚧 Ainda não implementado

O cronograma completo, com as tarefas semanais de cada dev e a situação de cada uma, está em [`docs/PLANO.md`](docs/PLANO.md).

- Criar a VM, apontar o domínio e validar o primeiro deploy com HTTPS.
- Classificação automática: `recompute_standings()` já existe em `apps/championships/services.py`, mas ainda não é chamado quando um jogo é encerrado.
- Fluxo de jogo: avançar período e encerrar a partida.
- Consumer WebSocket (`apps/matches/routing.py`). A página do jogo já se atualiza consultando o servidor; quando o consumer existir, ela passa a usá-lo automaticamente para atualizar na hora.
- Endpoints da API REST de jogos, eventos e estatísticas (os de times, campeonatos e classificação já existem).

---

## Organização de pastas

O repositório é um monorepo: o backend Django fica em `backend/`, e os
front-ends (web em Next.js e app em Expo) em `apps/`, compartilhando pacotes
TypeScript em `packages/`. O plano completo está em [`docs/PLANO_V2.md`](docs/PLANO_V2.md).

```
copa-amvi/
├── backend/                # Django: API, WebSocket, Django Admin (detalhes abaixo)
├── apps/
│   ├── web/                # Next.js (portal e painel na web)
│   └── mobile/             # Expo / React Native (iOS e Android)
├── packages/
│   ├── api-client/         # cliente da API gerado pelo orval (tipos, hooks, mocks MSW)
│   └── config/             # TypeScript e ESLint compartilhados
├── scripts/                # generate-schema.mjs (schema OpenAPI do Django)
├── package.json            # scripts do monorepo (pnpm + Turborepo)
├── pnpm-workspace.yaml, turbo.json, .npmrc
├── docker-compose.yml      # Postgres e Redis para desenvolvimento
├── docker-compose.prod.yml # produção: Nginx, Daphne, Postgres, Redis, backup
├── .env.production.example # modelo do .env do servidor
├── .github/workflows/      # CI (backend, imagem Docker, front-ends, cliente da API)
├── deploy/                 # Nginx e scripts do servidor (HTTPS, backup)
├── .editorconfig           # padrão de indentação e codificação
└── docs/
    ├── PLANO.md            # cronograma da primeira versão (disciplina)
    ├── PLANO_V2.md         # plano da v2: multicampeonato, web e mobile
    └── DEMO.md             # roteiro da demonstração
```

O backend:

```
backend/
├── manage.py
├── pyproject.toml          # metadados do projeto e configuração do ruff
├── requirements.txt        # dependências de produção
├── requirements-dev.txt    # + ferramentas de desenvolvimento (ruff)
├── Dockerfile              # imagem de produção (Daphne); contexto de build = backend/
├── docker/                 # entrypoint e healthcheck da imagem
├── .env.example            # modelo das variáveis de ambiente (desenvolvimento)
├── config/                 # projeto Django (configuração global)
│   ├── settings.py
│   ├── urls.py             # junta as rotas do site (/) e da API (/api/v1/)
│   ├── asgi.py             # HTTP + WebSocket (Channels)
│   └── wsgi.py
├── templates/              # templates do projeto (base.html, registration/…)
├── static/                 # CSS, JS e imagens do projeto
├── locale/
│   └── pt_BR/LC_MESSAGES/  # traduções (django.po / django.mo)
└── apps/
    ├── shared/             # NÃO é um app Django: só modelos abstratos
    │   └── models.py       # TimeStampedModel (created_at / updated_at)
    ├── accounts/           # usuários e autenticação
    ├── teams/              # cidades, estádios, times, jogadores
    ├── championships/      # campeonatos, inscrições de times e jogadores
    └── matches/            # jogos, escalações, eventos e tempo real
        └── routing.py      # rotas WebSocket
```

Cada app segue a mesma estrutura:

```
apps/<app>/
├── models.py, admin.py, apps.py
├── urls.py, views.py             # páginas do site (templates)
├── forms.py                      # formulários (criar quando necessário)
├── templates/<app>/              # templates do app
├── api/
│   ├── urls.py                   # rotas da API (router DRF)
│   └── views.py, serializers.py  # (criar quando necessário)
├── migrations/
└── tests/
```

Os namespaces das rotas são `<app>` para as páginas (ex.: `{% url "teams:detail" pk %}`) e `<app>_api` para a API.

### Regras de arquitetura

- **Chaves estrangeiras entre apps** usam string no formato `"app_label.Model"`, por exemplo `"championships.ChampionshipTeam"`. Isso evita importações circulares.
- **Todas as relações** declaram `related_name`.
- **Cada app tem `label` curto** (`accounts`, `teams`, …), mas fica no pacote `apps.<nome>`.
- **Lógica de negócio que envolve vários modelos** deve ficar em `services.py` do app. Assim as views do site e os viewsets da API chamam o mesmo código, sem duplicar regras.
- **Templates de cada app** ficam em `apps/<app>/templates/<app>/`. Os de uso geral, como `base.html` e as telas de login (`registration/`), ficam em `templates/` na raiz.
- **Todo texto exibido ao usuário** é escrito em inglês e marcado para tradução: `_()` / `gettext_lazy` no Python e `{% translate %}` nos templates. Todo campo de modelo tem `verbose_name`.

---

## Modelo de dados

| App | Modelo | Descrição |
|---|---|---|
| `accounts` | `User` | Usuário customizado com `role`: `ADMIN` ou `TABLE_OFFICIAL` (mesário) |
| `teams` | `City` | Município participante (padroniza o filtro por cidade) |
| | `Stadium` | Estádio (cidade, capacidade, coordenadas) |
| | `Team` | Time (sigla, escudo, cores, cidade, estádio da casa) |
| | `Player` | Jogador (nome, apelido, nascimento, foto, posição, documento único). Não aponta para time |
| `championships` | `Championship` | Edição do campeonato: ano, status, regulamento (texto e PDF), regras de pontuação e cartões |
| | `ChampionshipTeam` | Inscrição de um time num campeonato, com grupo, classificação consolidada, cartões e posição final (`rank`) |
| | `PlayerRegistration` | Vínculo jogador ↔ time no campeonato, com número da camisa e histórico |
| `matches` | `Match` | Jogo: status ao vivo, placar consolidado, pênaltis, link de transmissão (`streaming_url`), mesários designados |
| | `Lineup` | Súmula: titular/reserva, camisa e capitão |
| | `EventType` | Catálogo de tipos de evento (gol, gol contra, cartão…) |
| | `EventRole` | Papel do jogador no evento (autor, assistência, entra, sai…) |
| | `MatchEvent` | Evento do jogo: período, minuto e acréscimo, quem registrou, cancelamento |
| | `MatchEventParticipant` | Jogadores envolvidos num evento e o papel de cada um |

### Decisões importantes

- **Jogos ligados à inscrição, não ao time**: `Match`, `Lineup` e `MatchEvent` apontam para `ChampionshipTeam`, e não para `Team`. Assim, um jogo só envolve times inscritos naquele campeonato.
- **Placar e classificação guardados prontos**: `Match.home_score/away_score` e as estatísticas de `ChampionshipTeam` ficam gravados no banco. Isso deixa as consultas públicas baratas; quem atualiza esses campos é a camada de serviço.
- **Tipos de evento como dados**: `EventType` é uma tabela, não uma lista fixa no código, para permitir novos tipos sem deploy. O campo `score_effect` diz se o evento altera o placar do próprio time ou do adversário (gol contra).
- **Eventos nunca são apagados**: uma correção marca `is_canceled` e registra quem cancelou e por quê. Isso preserva a auditoria e permite transmitir a correção ao vivo.
- **Histórico de vínculos**: um jogador que sai do time recebe `released_on`, e a inscrição não é removida.
- **Validações entre tabelas** (ex.: um jogador ativo em só um time por campeonato) estão em `clean()` dos modelos. Os serializers devem chamar essas validações.
- **Período do jogo é numérico** (1º tempo = 1 … pênaltis = 5), para a timeline ficar em ordem cronológica, incluindo a prorrogação.
- **Posição na tabela vem do serviço**: critérios como confronto direto não cabem num `ORDER BY`. Por isso o serviço aplica o regulamento completo e grava a posição final em `ChampionshipTeam.rank`, que é o que a tabela pública usa para ordenar.
- **Cidade é uma tabela** (`City`, UF padrão `PI`), não texto livre, para que grafias diferentes não quebrem os filtros.

### Catálogo de eventos

A migration `apps/matches/migrations/0002_seed_event_types_and_roles.py` cadastra os itens abaixo. O `code` é o identificador usado no código e nas consultas de estatísticas; não o altere. O nome exibido pode ser editado.

**Tipos de evento** (`EventType`)

| Código | Nome | Efeito no placar |
|---|---|---|
| `goal` | Gol | a favor do time |
| `penalty-goal` | Gol de pênalti | a favor do time |
| `own-goal` | Gol contra | a favor do adversário |
| `penalty-missed` | Pênalti perdido | — |
| `yellow-card` | Cartão amarelo | — |
| `second-yellow-card` | Segundo cartão amarelo | — (conta como amarelo e vermelho) |
| `red-card` | Cartão vermelho | — |
| `substitution` | Substituição | — |
| `shootout-goal` / `shootout-missed` | Pênalti convertido / perdido na disputa | — (vai para o placar de pênaltis) |
| `period-start` / `period-end` | Início / fim do período | — (sem time) |

**Papéis** (`EventRole`): `scorer` (autor do gol), `assist` (assistência), `own-goal-author` (autor do gol contra), `penalty-taker` (cobrador), `goalkeeper` (goleiro), `booked-player` (jogador punido), `player-in` (jogador que entra), `player-out` (jogador que sai).

O gol contra usa o papel `own-goal-author`, e não `scorer`, para nunca contar na artilharia.

---

## Como rodar

### Pré-requisitos

- Python 3.12+
- Docker (para o Postgres e o Redis de desenvolvimento). Sem Docker, instale o PostgreSQL 14+ localmente e ajuste o `DATABASE_URL`.

### Passo a passo

#### Backend (Django)

```bash
cd copa-amvi

# 1. Banco de dados e Redis
docker compose up -d

cd backend

# 2. Ambiente virtual
python -m venv .venv
source .venv/Scripts/activate      # Windows (Git Bash)
# .venv\Scripts\Activate.ps1       # Windows (PowerShell)
# source .venv/bin/activate        # Linux / macOS

# 3. Dependências (inclui as ferramentas de desenvolvimento)
pip install -r requirements-dev.txt

# 4. Variáveis de ambiente
cp .env.example .env
# edite o .env e defina SECRET_KEY (o DATABASE_URL padrão já aponta
# para o Postgres do docker compose)

# 5. Tabelas e dados iniciais
python manage.py migrate
python manage.py createsuperuser

# 6. Servidor (ASGI via Daphne: HTTP + WebSocket)
python manage.py runserver
```

A API sobe em `http://localhost:8000/`, com a documentação em `http://localhost:8000/api/docs/`.

#### Front-ends (web e mobile)

Pré-requisitos: Node.js 22+ e pnpm (`corepack enable` instala a versão fixada no `package.json`).

```bash
# na raiz do repositório
pnpm install

pnpm dev:web        # Next.js em http://localhost:3000 (repassa /api e /admin ao Django)
pnpm dev:mobile     # Expo: abra no Expo Go ou num emulador

pnpm lint           # ESLint em todos os pacotes
pnpm typecheck      # TypeScript em todos os pacotes
pnpm build          # build de produção
pnpm format         # Prettier
```

- **Web:** se o Django não estiver em `http://localhost:8000`, defina `DJANGO_ORIGIN`.
- **Mobile:** copie `apps/mobile/.env.example` para `apps/mobile/.env.local` e ajuste
  `EXPO_PUBLIC_API_URL` (no celular físico, use o IP da sua máquina na rede local).

#### Cliente da API (contrato)

Os tipos e hooks TypeScript são gerados a partir do OpenAPI do Django. Sempre que
mudar serializers, views ou rotas da API:

```bash
pnpm api:generate   # gera packages/api-client/openapi.yaml e roda o orval
```

Faça commit do resultado junto com a mudança no backend: o CI falha se o cliente
estiver desatualizado. O script usa o Python de `backend/.venv` quando ele existe.

### Variáveis de ambiente

| Variável | Exemplo | Descrição |
|---|---|---|
| `SECRET_KEY` | — | Chave secreta do Django (obrigatória) |
| `DEBUG` | `True` | Modo debug |
| `ALLOWED_HOSTS` | `localhost,127.0.0.1` | Hosts permitidos, separados por vírgula |
| `DATABASE_URL` | `postgres://copa_amvi:copa_amvi@localhost:5432/copa_amvi` | Conexão com o PostgreSQL |
| `DB_CONN_MAX_AGE` | `60` | Tempo (s) que conexões persistentes ficam abertas |
| `REDIS_URL` | `redis://localhost:6379/0` | Camada do Channels; vazio usa memória |
| `CORS_ALLOWED_ORIGINS` | `http://localhost:5173` | Origens externas que podem chamar a API, separadas por vírgula |
| `CSRF_TRUSTED_ORIGINS` | `https://copaamvi.com.br` | Obrigatório em produção para os formulários funcionarem com HTTPS |
| `EMAIL_URL` | `consolemail://` | Envio de e-mail. Em produção: `smtp+tls://usuario:senha@smtp.exemplo.com:587` |
| `DEFAULT_FROM_EMAIL` | `Copa AMVI <nao-responda@...>` | Remetente dos e-mails (ex.: recuperação de senha) |

Para gerar uma `SECRET_KEY`:

```bash
python -c "from django.core.management.utils import get_random_secret_key as g; print(g())"
```

---

## Endpoints disponíveis

| Método | Rota | Descrição |
|---|---|---|
| `POST` | `/api/v1/auth/token/` | Login: recebe `username` e `password` e devolve `access` e `refresh` |
| `POST` | `/api/v1/auth/token/refresh/` | Renova o token de acesso |
| — | `/api/v1/accounts/` | *(router vazio)* |
| `GET` | `/api/v1/teams/` | Lista e consulta de times (somente leitura) |
| `GET` | `/api/v1/championships/` | Lista e consulta de campeonatos publicados (somente leitura) |
| `GET` | `/api/v1/championships/standings/` | Classificação; aceita filtros `championship`, `group` e `team` |
| `GET` | `/api/v1/matches/` e `/api/v1/matches/<uuid>/` | Lista e consulta de partidas publicadas; filtros por campeonato, status, fase e rodada |
| `GET` | `/api/v1/matches/events/` | Eventos e participantes; filtros por partida, tipo, time, período e cancelamento |
| `GET` | `/api/v1/matches/statistics/` | Artilharia, assistências e cartões; aceita `championship` e `team` |
| — | `/admin/` | Django Admin |
| `GET` | `/api/docs/` | Documentação interativa (Swagger UI) |
| `GET` | `/api/redoc/` | Documentação em formato de leitura (ReDoc) |
| `GET` | `/api/schema/` | Schema OpenAPI 3 (YAML; `?format=json` para JSON) |

Nas requisições autenticadas, envie o cabeçalho `Authorization: Bearer <access_token>`.

---

## Documentação da API (Swagger)

A documentação é gerada automaticamente pelo [drf-spectacular](https://drf-spectacular.readthedocs.io/) a partir dos serializers e viewsets. Cada endpoint novo aparece nela sem configuração extra.

Com o servidor rodando, acesse `http://localhost:8000/api/docs/`. Para testar rotas protegidas:

1. Chame `POST /api/v1/auth/token/` com usuário e senha e copie o campo `access`.
2. Clique em **Authorize** e cole o token (sem o prefixo `Bearer`).
3. O token continua salvo mesmo ao recarregar a página.

O botão **Authorize** só aparece quando existe pelo menos um endpoint que exige JWT, ou seja, depois que os primeiros viewsets forem criados.

Para exportar o schema (por exemplo, para gerar um cliente no front-end ou validar no CI):

```bash
python manage.py spectacular --validate --file schema.yml
```

Para melhorar a documentação de um endpoint específico, use `@extend_schema` nos viewsets:

```python
from drf_spectacular.utils import extend_schema


@extend_schema(tags=["Jogos"], summary="Timeline do jogo")
def timeline(self, request, pk=None): ...
```

---

## Tradução (i18n)

O código é escrito em inglês e traduzido para pt-BR, que é o idioma padrão. O inglês fica disponível pelo seletor de idioma (`/i18n/setlang/`).

As traduções ficam em `locale/pt_BR/LC_MESSAGES/django.po`. Depois de adicionar ou alterar textos marcados com `_()` ou `{% translate %}`:

```bash
python manage.py makemessages -l pt_BR --ignore=.venv   # atualiza o django.po
# edite o django.po e preencha os msgstr vazios
python manage.py compilemessages --ignore=.venv         # gera o django.mo
```

Os dois comandos precisam do **GNU gettext** instalado:
- Linux: `apt install gettext`
- macOS: `brew install gettext`
- Windows: instalador em https://mlocati.github.io/articles/gettext-iconv-windows.html

O `django.mo` compilado fica versionado, então só quem altera traduções precisa do gettext.

---

## Integrações externas

As duas APIs são públicas e gratuitas, sem chave:

| Serviço | Uso | Onde |
|---|---|---|
| [Open-Meteo](https://open-meteo.com) | Previsão do tempo na hora do jogo, pelas coordenadas do estádio (até 16 dias à frente) | `apps/matches/weather.py` |
| [IBGE Localidades](https://servicodados.ibge.gov.br/api/docs/localidades) | Importação dos municípios de um estado | `python manage.py import_ibge_cities` |

As chamadas usam um cliente HTTP mínimo da biblioteca padrão (`apps/shared/http.py`), com tempo-limite curto. Se a API falhar, a previsão simplesmente não aparece; a página nunca quebra. A previsão fica em cache por 30 minutos.

```bash
python manage.py import_ibge_cities --dry-run          # mostra o que mudaria
python manage.py import_ibge_cities                    # importa as cidades do PI
python manage.py import_ibge_cities --update-names     # aplica a grafia oficial (ex.: Jaicós)
```

---

## Comandos úteis

Comandos do backend, executados em `backend/`:

```bash
python manage.py check                 # valida a configuração
python manage.py makemigrations        # gera migrations após alterar modelos
python manage.py migrate               # aplica migrations
python manage.py test apps             # roda os testes

ruff check .                           # verifica estilo e erros comuns
ruff check . --fix                     # corrige o que for automático
ruff format .                          # formata o código

docker compose down                    # para o Postgres e o Redis
docker compose down -v                 # para e APAGA os dados do banco
```

Em produção, instale só o `requirements.txt`; o `requirements-dev.txt` traz ferramentas que não são necessárias no servidor.
