# Plano de implementação v2: multicampeonato, Web (Next.js) + Mobile (Expo)

Plano para:

1. Transformar o sistema, hoje pensado para um único campeonato, numa plataforma que gerencia **vários campeonatos com formatos e modalidades diferentes** (pontos corridos, grupos, mata-mata; campo, society, futsal).
2. Migrar o front-end de templates Django para **Next.js (web)** e **Expo/React Native (iOS e Android)**, com **paridade total** entre as plataformas e **migração gradual**.

> Plano elaborado em 19/12/2026 para uma equipe de 4 devs fullstack. Sprints de 2 semanas, contadas a partir do início do projeto (S1, S2…). Atualize os checkboxes conforme as tarefas forem concluídas.
>
> **Premissas confirmadas:** um único organizador (sem multi-tenant), com nome e marca configuráveis; várias modalidades de futebol.

---

## 1. Decisões de arquitetura

| Tema | Decisão | Motivo |
|---|---|---|
| Backend | Django atual, que passa a ser **API + WebSocket + Django Admin** | As regras já estão em `services.py`; só falta expor por API |
| Competições | **Motor de formatos** com fases configuráveis (seção 2) | Cada campeonato combina fases de pontos corridos, grupos e mata-mata |
| Web | **Next.js** (App Router, SSR/ISR) + Tailwind + shadcn/ui | SEO e prévia de link no WhatsApp para o portal público |
| Mobile | **Expo** (Expo Router, EAS Build/Update) + NativeWind + react-native-reusables | Um código para iOS e Android, com aparência nativa |
| Linguagem | **TypeScript** em todo o front | Tipos gerados direto do OpenAPI |
| Repositório | **Monorepo** (pnpm + Turborepo) neste mesmo repositório | Um PR só pode mudar API, web e mobile da mesma feature |
| Contrato | OpenAPI (`drf-spectacular`) → **orval** gera tipos, hooks do TanStack Query e **mocks MSW** | Front e back andam em paralelo |
| Auth web | **Sessão do Django** (cookie no mesmo domínio via Nginx) + CSRF | Já funciona hoje, inclusive no WebSocket |
| Auth mobile | **JWT** (SimpleJWT, já configurado) + `expo-secure-store` | App nativo não usa cookie de sessão |
| Tempo real | WebSocket do Channels; **middleware JWT** novo para o mobile | `AuthMiddlewareStack` só entende sessão |
| Organizador | **Único**. Nome, logo e cores vêm de uma configuração (`SiteSettings`), não do código | "AMVI" está fixo nos templates |
| Torcedor | **Sem conta**: campeonatos/times favoritos e push ficam no dispositivo | Hoje o torcedor já é anônimo |
| Migração | **Strangler fig via Nginx**: cada rota migrada passa a ser servida pelo Next | Nada para de funcionar durante a migração |
| i18n | pt-BR (padrão) e inglês, catálogo compartilhado em `packages/i18n` | Mantém o que o site já oferece |

### Estrutura do monorepo

```
sd-copa-amvi/
├── backend/                  # Django (movido da raiz na S1)
│   └── apps/championships/formats/   # motor de formatos (seção 2)
├── apps/
│   ├── web/                  # Next.js: (public) / (official) / (admin)
│   └── mobile/               # Expo:    (public) / (official) / (admin)
├── packages/
│   ├── api-client/           # gerado pelo orval (NÃO editar à mão)
│   ├── core/                 # auth, query client, WebSocket, formatação
│   ├── tokens/               # cores, tipografia, espaçamentos
│   ├── ui-web/               # componentes web
│   ├── ui-native/            # componentes mobile
│   └── i18n/                 # traduções pt-BR / en
└── deploy/  docs/  .github/  turbo.json  pnpm-workspace.yaml
```

> **Atenção:** mover o Django para `backend/` muda os caminhos de Dockerfile, CI e compose. O PR precisa ser feito pelo Dev 1 **no primeiro dia**, com todos os outros PRs já integrados.

---

## 2. Motor de competições

### 2.1 O que o código atual não suporta

| Situação hoje | Arquivo | Problema |
|---|---|---|
| Fases são um enum fixo (`GROUP`, `ROUND_OF_16` … `FINAL`) | `matches/models.py` (`Match.Stage`) | Não há como ter pontos corridos puro, duas fases de grupos, 32 avos ou playoffs de liga |
| Classificação calculada com **todos** os jogos encerrados do campeonato | `championships/services.py` (`recompute_standings`) | **Bug latente:** jogos de mata-mata entram na tabela dos grupos |
| Pontuação no `Championship` e classificação no `ChampionshipTeam` | `championships/models.py` | Só existe uma tabela por campeonato; fases diferentes não têm tabelas próprias |
| Critérios de desempate fixos no código | `recompute_standings` | Cada regulamento tem sua ordem (confronto direto antes ou depois do saldo etc.) |
| Mata-mata sem confronto, ida e volta, agregado ou avanço automático | — | O admin cria cada jogo à mão e não há chaveamento |
| Períodos fixos e empate sempre permitido até a prorrogação | `matches/services.py` (`NEXT_PERIODS`) | Pontos corridos não tem prorrogação; mata-mata não pode terminar empatado |
| Escalação fixa de 7 a 11 titulares | `matches/services.py` (`MIN_STARTERS`, `MAX_STARTERS`) | Futsal tem 5, society 6–8 |
| Formações táticas pensadas para 11 | `matches/formation.py` | Futsal e society têm outras formações |

### 2.2 Novo modelo de domínio

```
Modality (modalidade: modelo de regras)
  └─ copiada para ─→ Championship.rules (cópia editável, para que mudar a modalidade não altere campeonatos antigos)

Championship
  ├─ Stage (fase, ordenada)          type = LEAGUE | GROUPS | KNOCKOUT
  │    ├─ Group (A, B…)              só em GROUPS
  │    ├─ StageEntry                 time na fase + classificação dessa fase (substitui os campos de ChampionshipTeam)
  │    ├─ Round (rodada)             "Rodada 3", "Quartas de final"
  │    └─ Tie (confronto)            só em KNOCKOUT: 1 ou 2 jogos, agregado, vencedor
  │         └─ origem de cada lado:  "1º do grupo A", "vencedor do confronto 5", "perdedor da semi 1" (3º lugar), manual
  └─ ChampionshipTeam                inscrição do time + jogadores (fica só com inscrição e disciplina)

Match → stage, group?, round, tie?, leg (1/2)        (substitui o enum Match.Stage)
```

**Regras por modalidade** (`Modality` e `Championship.rules`): jogadores em campo, mínimo para iniciar, tamanho do banco, limite de substituições (ou ilimitadas e volantes, como no futsal), quantidade e duração dos períodos, prorrogação, pênaltis, formações disponíveis e **tipos de evento disponíveis** (por exemplo, falta acumulada no futsal).

**Regras por fase** (`Stage`):

| Configuração | LEAGUE / GROUPS | KNOCKOUT |
|---|---|---|
| Pontos por vitória/empate/derrota | ✔ | — |
| Turnos (1 = turno único, 2 = ida e volta) | ✔ | — |
| Jogos por confronto (1 ou 2) | — | ✔ |
| Empate resolvido por | — | prorrogação + pênaltis / só pênaltis / gols fora |
| Critérios de desempate (lista ordenada) | ✔ | agregado → gols fora (opcional) → pênaltis |
| Classificação para a próxima fase | N primeiros por grupo (+ melhores 3ºs); cruzamento (1A×2B, ranking geral ou sorteio) | vencedores avançam; disputa de 3º opcional |

### 2.3 Motor de formatos (padrão Strategy)

```python
# backend/apps/championships/formats/base.py
class StageFormat:
    def generate_fixtures(self, stage): ...      # cria rodadas, confrontos e jogos
    def compute_standings(self, stage): ...      # só com jogos DESTA fase
    def allowed_transitions(self, match): ...    # substitui NEXT_PERIODS fixo
    def on_match_finished(self, match): ...      # recalcula tabela OU resolve confronto e preenche o próximo
    def qualified(self, stage): ...              # quem avança e com qual seed
```

- `LeagueFormat` atende `LEAGUE` e `GROUPS` (grupos são várias ligas). Tabela por turno com o método do círculo, folga quando o número de times é ímpar e equilíbrio de mando; o returno espelha o turno.
- `KnockoutFormat`: chave com cabeças de chave, *byes* quando o número de times não é potência de 2, ida e volta com agregado.
- **Desempates registrados como funções** (`points`, `wins`, `goal_difference`, `goals_for`, `head_to_head`, `fewer_red_cards`, `fewer_yellow_cards`, `draw_lots`…). A ordem atual do código vira o preset padrão "Regulamento AMVI".
- `finish_match` passa a chamar `stage.format.on_match_finished(match)`, sempre dentro de `transaction.atomic` e com o broadcast em `on_commit`, como hoje.

### 2.4 Presets de formato (para o assistente de criação)

| Preset | Fases |
|---|---|
| Pontos corridos | 1 × LEAGUE (turno único ou ida e volta) |
| Mata-mata | 1 × KNOCKOUT (jogo único ou ida e volta) |
| Copa | GROUPS → KNOCKOUT |
| Liga + playoffs | LEAGUE → KNOCKOUT (os N primeiros) |
| Personalizado | Qualquer sequência de fases |

**Fora do escopo da v1:** sistema suíço, repescagem / chave de perdedores, agendamento automático de datas e estádios (a tabela é gerada com datas "a definir" e o admin preenche).

### 2.5 Migração dos dados existentes

- Cada campeonato atual recebe a modalidade "Futebol de campo" com as regras de hoje (7–11, períodos atuais).
- É criada uma fase `GROUPS` (ou `LEAGUE`, se não houver grupos) a partir de `ChampionshipTeam.group`; a classificação passa para `StageEntry`.
- Jogos com `Match.Stage` de mata-mata vão para uma fase `KNOCKOUT`, com um confronto por jogo.
- **Testes de referência (golden tests):** a classificação recalculada pelo motor novo precisa bater com a atual para os jogos de grupo dos dados do `seed_demo`. A única diferença aceita é a correção do bug do mata-mata.

---

## 3. Inventário de funcionalidades (paridade web + mobile)

Cada item só está **pronto** quando funciona **na web e no mobile**.

| # | Funcionalidade | Público | Fase | Dono |
|---|---|---|---|---|
| P1 | Início **multicampeonato**: campeonatos em andamento, ao vivo agora (de todos), próximos, resultados, favoritos | Torcedor | 1 | Dev 4 |
| P2 | Calendário com filtros (campeonato, modalidade, cidade, fase/rodada, situação, time) | Torcedor | 1 | Dev 4 |
| P3 | Página do jogo ao vivo: placar, agregado/pênaltis, lances, escalações (formação da modalidade), YouTube, clima | Torcedor | 1 | Dev 3 |
| P4 | Estatísticas por campeonato e por fase | Torcedor | 1 | Dev 4 |
| P5 | Campeonato: visão por formato, com **tabela por grupo**, **chaveamento**, jogos por rodada/fase e regulamento | Torcedor | 1 | Dev 2 |
| P6 | Times: lista e detalhe (campanha por campeonato, elenco, jogos, artilheiros) | Torcedor | 1 | Dev 2 |
| P7 | Troca de idioma; marca configurável | Todos | 1 | Dev 1 |
| M1 | Login, logout, troca e recuperação de senha | Mesário/Admin | 1 | Dev 1 |
| M2 | Minhas designações | Mesário | 2 | Dev 1 |
| M3 | Escalação conforme a modalidade (titulares, banco, capitão, camisas, formação) | Mesário | 2 | Dev 4 |
| M4 | Súmula com os tipos de evento da modalidade; cancelamento com motivo | Mesário | 2 | Dev 3 |
| M5 | Controle da partida conforme a fase (empate permitido? prorrogação? pênaltis? agregado?) | Mesário | 2 | Dev 3 |
| C1 | Modalidades: criar e editar regras e tipos de evento | Admin | 3 | Dev 4 |
| C2 | **Assistente de campeonato**: modalidade → preset → fases → inscrições → gerar tabela/chave | Admin | 3 | Dev 2 |
| C3 | Encerrar fase e avançar classificados (automático, com ajuste manual e sorteio) | Admin | 3 | Dev 3 |
| A1 | Editar jogos gerados (data, estádio), W.O., designar mesários | Admin | 3 | Dev 3 |
| A2 | Inscrição de times e jogadores por campeonato | Admin | 3 | Dev 2 |
| A3 | Times, jogadores, estádios e cidades (com upload de escudo e foto) | Admin | 3 | Dev 4 |
| A4 | Cadastro de mesários; configuração da marca | Admin | 3 | Dev 1 |
| N1 | Push: gol, início e fim de jogo, avanço de fase, por campeonato/time seguido | Torcedor | 3 | Dev 1 |

Hoje **toda a API é somente leitura**. Os endpoints de escrita e o motor de competições são o maior trabalho de backend.

---

## 4. Como os 4 devs trabalham em paralelo

### 4.1 Divisão por domínio, de ponta a ponta

Cada dev é dono de um domínio e entrega a fatia inteira: **API + testes + web + mobile**.

| Dev | Domínio | Pacote compartilhado que mantém |
|---|---|---|
| **Dev 1** | Contas, auth, i18n, marca, infraestrutura, push, lojas | `core` (auth), `i18n`, `api-client` (pipeline do orval), CI |
| **Dev 2** | **Competições**: campeonatos, fases, classificação, chaveamento, geração de tabela | `championships/formats` (motor) |
| **Dev 3** | Partidas: súmula, controle, regras de período, tempo real | `core` (WebSocket) |
| **Dev 4** | Portal público, escalação, modalidades e cadastros básicos | `tokens`, `ui-web`, `ui-native` (design system) |

O Dev 2 fica com o domínio mais pesado (o motor). Por isso o design system passou para o Dev 4 e o pipeline do cliente da API para o Dev 1.

### 4.2 Contrato primeiro

1. **PR de contrato** (pequeno, revisão em até 24 h): serializers e views com `extend_schema`, sem a lógica completa. O CI regenera o `api-client` e os mocks MSW.
2. Em paralelo: o backend implementa a lógica com testes, e web e mobile desenvolvem contra os mocks.
3. A feature vai ao ar quando os três estiverem integrados.

**O contrato do motor de competições (fases, grupos, tabela por fase, chaveamento) é o mais crítico.** O Dev 2 publica até o **meio da S2**, para que Dev 3 e Dev 4 desenhem as telas sobre ele mesmo antes de o motor ficar pronto.

### 4.3 Regras de colaboração

- **CODEOWNERS** por pasta: `packages/ui-*` e `packages/tokens` → Dev 4; `packages/core` → Dev 1 ou Dev 3; `championships/formats/` → Dev 2; `matches/services.py` → Dev 3.
- **Revisão cruzada:** todo PR é revisado por alguém de **outro** domínio. Mudanças no motor exigem revisão do Dev 3, porque afetam o fluxo da partida.
- **PRs pequenos** (até ~400 linhas); branches curtas a partir da `main`, integradas em até 2–3 dias.
- **Nada de componente duplicado:** componentes compartilhados (card de jogo, tabela, chaveamento) vão para `ui-web` / `ui-native`.
- **Rituais:** planejamento a cada sprint (1 h), daily assíncrona, demo no fim da sprint com **web e celular lado a lado**.

### 4.4 Definição de pronto (por funcionalidade)

- [ ] Endpoint com testes (permissões incluídas) e documentado no Swagger
- [ ] Tela na web (responsiva) e no mobile (iOS e Android testados)
- [ ] Funciona com **pelo menos dois formatos** (pontos corridos e copa) e **duas modalidades** (campo e futsal), quando se aplicar
- [ ] Estados de carregando, vazio e erro
- [ ] Textos traduzidos (pt-BR e en)
- [ ] Acessibilidade básica: contraste, rótulos e leitor de tela
- [ ] Teste E2E do fluxo principal (Playwright na web, Maestro no mobile)
- [ ] Rota correspondente trocada no Nginx (quando substitui uma página Django)

---

## 5. Fases

| Fase | Sprints | Entrega |
|---|---|---|
| 0. Fundação | S1 (2 sem.) | Monorepo, design system base, cliente da API, auth no WebSocket, desenho do motor |
| 1. Motor + portal público | S2–S4 (6 sem.) | Motor de competições com os dados migrados; toda a área do torcedor na web e no mobile |
| 2. Mesário | S5–S6 (4 sem.) | Escalação, súmula e controle conforme modalidade e fase; geradores de tabela no backend |
| 3. Administração e push | S7–S9 (6 sem.) | Assistente de campeonato, modalidades, cadastros, avanço de fase, notificações |
| 4. Lançamento | S10 (2 sem.) | Lojas, desligar templates, estabilização |

**Total estimado: ~20 semanas** (antes eram ~16; o motor de competições acrescenta cerca de 4).

---

### Fase 0: Fundação (S1)

A Fase 0 é a única **com dependências fortes entre os devs**: ela cria o que as outras fases usam para trabalhar em paralelo. Por isso, a ordem abaixo importa.

#### Tarefas bloqueantes (caminho crítico)

| # | Tarefa | Dono | Prazo | Bloqueia |
|---|---|---|---|---|
| B1 | Mover o Django para `backend/` | Dev 1 | D1 | **Todos**: qualquer PR aberto antes vira conflito em centenas de arquivos |
| B2 | Esqueleto do monorepo (pnpm, Turborepo, `apps/*`, `packages/*` vazios) | Dev 1 | D2 | Dev 4 (onde colocar tokens, componentes, core) |
| B3 | Contrato das mensagens do WebSocket (tipo TypeScript + doc) | Dev 3 + Dev 4 | D2 | Dev 4 (`useMatchLive`); o OpenAPI não descreve WebSocket |
| B4 | ADR do motor de competições aprovado | Dev 2 (revisão: todos) | D3 | Dev 2 (modelos), Dev 3 (regras da partida na S2), Dev 4 (Figma de tabela e chaveamento) |
| B5 | Convenções da API (formato de erro, paginação) | Dev 3 | D4 | Dev 1 (orval): mudar depois altera todos os tipos gerados |
| B6 | Pipeline do orval + mocks MSW | Dev 1 | D5 | Todas as telas da Fase 1 |
| B7 | `packages/tokens` | Dev 4 | D5 | Todas as telas da Fase 1 |
| B8 | Componentes base | Dev 4 | D10 | Todas as telas da Fase 1 |
| — | Contas Apple/Google | Responsável pelo projeto | D1 | Lançamento (a verificação pode levar semanas) |

#### Sequência da sprint

```
        D1        D2        D3        D4        D5        D6 ─────────── D10
Dev 1   [B1 mover]─[B2 monorepo]──────[B6 orval + MSW]───[CI, Nginx, SiteSettings, i18n]
Dev 2   [rascunho ADR]─[golden tests]─[B4 revisão]─[modelos do motor ─────────────────]
Dev 3   [doc convenções]─[B3 contrato WS]──[B5 convenções]─[permissões, JWT no WS, consumer]
Dev 4   [Figma / identidade]─[B3]─────[Figma tabela/chave]─[B7 tokens]─[B8 componentes ─]
Todos                               ▲ reunião do ADR (1 h)
```

#### O que fazer enquanto se espera

- **D1, durante a mudança de pastas:** congelar PRs. Dev 2 escreve o ADR, Dev 3 redige as convenções da API em markdown e Dev 4 trabalha no Figma. Nada disso toca o repositório. Se possível, fazer a mudança no último dia da sprint anterior.
- **Golden tests antes do ADR aprovado:** eles testam o comportamento **atual**, então não dependem do modelo novo. Isso ocupa o Dev 2 entre o rascunho e a aprovação.
- **Telas da Fase 1 antes do B8:** quem começar antes usa componentes provisórios e troca depois. O que não pode é criar componentes próprios em paralelo ao design system.

**Dev 1: monorepo, infraestrutura e cliente da API**
- [x] [B1] Mover o Django para `backend/` e ajustar Dockerfile, compose e CI (dia 1)
- [x] [B2] pnpm workspaces + Turborepo; ESLint, Prettier e TypeScript estrito compartilhados
- [x] [B2] Esqueletos de `apps/web` (Next.js) e `apps/mobile` (Expo Router)
- [x] [B6] orval: tipos, hooks e mocks MSW a partir de `/api/schema/`; job no CI que falha se o cliente estiver desatualizado
- [x] CI de JS: Prettier, lint, typecheck, build e bundle Android do app
- [ ] EAS Build de preview a cada PR (depende da conta Expo e do secret `EXPO_TOKEN` no GitHub)
- [ ] Nginx servindo o Next em rotas escolhidas; `/api`, `/ws`, `/admin` e `/static` continuam no Django
- [ ] `SiteSettings` (nome, logo, cores) e remoção do "AMVI" fixo nos templates
- [ ] **Ação do responsável pelo projeto:** criar as contas Apple Developer (US$ 99/ano) e Google Play (US$ 25). A verificação de organização na Apple pode levar semanas

**Dev 2: desenho do motor de competições**
- [ ] [B4] ADR em `docs/adr/` com o modelo da seção 2 revisado pelo time inteiro (é a decisão mais cara de mudar depois)
- [ ] Modelos `Modality`, `Stage`, `Group`, `StageEntry`, `Round`, `Tie` e novos campos em `Match`
- [ ] Testes de referência (golden tests) da classificação atual, **antes** de mexer nela

**Dev 3: backend para clientes externos**
- [ ] [B5] Convenções da API: formato de erro, paginação e filtros, `extend_schema` obrigatório
- [ ] [B3] Contrato das mensagens do WebSocket (tipo TypeScript em `packages/core` + doc), combinado com o Dev 4
- [ ] Permissões DRF reaproveitando `accounts/decorators.py` e `matches/permissions.py`
- [ ] Middleware JWT para WebSocket, mantendo a sessão para a web
- [ ] Consumer enviando o **conteúdo** da atualização (placar, evento, agregado), não só `match_update`
- [ ] CORS, `CSRF_TRUSTED_ORIGINS` e `AllowedHostsOriginValidator` ajustados às novas origens

**Dev 4: design system e core**
- [ ] Identidade visual: paleta (com modo escuro), tipografia, ícones; protótipo das telas principais no Figma, **incluindo chaveamento e tabela por grupos**
- [ ] [B7] `packages/tokens` consumido pelo Tailwind e pelo NativeWind
- [ ] [B8] Componentes base nas duas plataformas: Button, Input, Select, Card, Badge, Escudo, Tabs, Sheet/Dialog, Toast, Skeleton, EmptyState
- [ ] `packages/core`: QueryClient, `useMatchLive(matchId)` com reconexão e *fallback* para polling, datas no fuso `America/Fortaleza`

**Pronto quando:** a web e o mobile mostrarem a lista de jogos vinda da API real, com o design system, o CI estiver verde e o ADR do motor estiver aprovado.

---

### Fase 1: Motor de competições + portal público (S2–S4)

**Dev 2: motor (S2) → páginas de campeonato (S3–S4)**
- [ ] **S2:** contrato da API de fases, grupos, tabela por fase e chaveamento publicado no meio da sprint
- [ ] **S2:** `LeagueFormat.compute_standings` por fase/grupo, desempates configuráveis, preset "Regulamento AMVI"
- [ ] **S2:** migração dos dados (seção 2.5) com os golden tests passando
- [ ] **S3:** página do campeonato que se adapta ao formato: abas Classificação (por grupo), Chaveamento, Jogos (por rodada/fase), Regulamento
- [ ] **S3–S4:** componente de **chaveamento**: rolagem horizontal na web; no mobile, uma rodada por tela com gesto de deslizar
- [ ] **S4:** telas de times (lista e detalhe, com campanha por campeonato)
- [ ] Nginx: migrar `/championships/` e `/teams/` (somente leitura)

**Dev 3: regras da partida (S2) → página do jogo (S3–S4)**
- [ ] **S2:** `allowed_transitions` substituindo `NEXT_PERIODS`, conforme modalidade (períodos) e fase (empate permitido, prorrogação, pênaltis)
- [ ] **S2:** confronto de ida e volta: agregado e resolução (gols fora, se configurado, e pênaltis só no jogo de volta)
- [ ] **S2:** `KnockoutFormat.on_match_finished`: definir o vencedor do confronto e preencher o próximo
- [ ] **S2:** escalação validada pelas regras do campeonato (substitui `MIN_STARTERS`/`MAX_STARTERS`); formações por número de jogadores em `formation.py`
- [ ] **S3–S4:** página do jogo: placar, "jogo de volta: agregado 2×1", pênaltis, lance a lance em tempo real, escalações, YouTube, clima
- [ ] Teste de carga simples do WebSocket
- [ ] Nginx: migrar `/matches/<id>/live/`

**Dev 1: shell, auth e SEO**
- [ ] Navegação (abas no mobile, cabeçalho na web), seletor de idioma, marca vinda do `SiteSettings`
- [ ] Login/logout (web: sessão; mobile: JWT com refresh automático), troca de senha
- [ ] Recuperação de senha via API; o link do e-mail abre a web, ou o app via deep link
- [ ] SEO: metadados, Open Graph dinâmico por jogo e por campeonato, `sitemap.xml`
- [ ] Nginx: migrar `/accounts/login/` e rotas de senha

**Dev 4: início, calendário e estatísticas**
- [ ] API: endpoint da página inicial **multicampeonato** e filtros do calendário (incluindo modalidade e fase)
- [ ] Início: campeonatos em andamento (carrossel), "Ao vivo agora" de todos, seguir campeonatos e times (salvos no dispositivo)
- [ ] Calendário com filtros e rolagem infinita
- [ ] Central de estatísticas com seletor de campeonato e fase
- [ ] Nginx: migrar `/`, `/matches/` (visão pública) e `/matches/stats/`

**Pronto quando:** os dados atuais estiverem migrados para o motor sem diferença na classificação, um campeonato de **pontos corridos** e uma **copa** (criados via `seed_demo` atualizado) aparecerem corretamente na web e no app, e o torcedor conseguir fazer tudo o que faz hoje.

---

### Fase 2: Mesário (S5–S6)

Fase mais crítica: é usada **durante o jogo**, muitas vezes com internet ruim no estádio.

**Dev 1: área do mesário**
- [ ] API e tela "Minhas designações" (de todos os campeonatos), com atalhos para escalação e súmula
- [ ] Guardas de rota por papel (`(official)`, `(admin)`) na web e no mobile
- [ ] Biometria opcional para reabrir o app

**Dev 3: súmula e controle**
- [ ] API de escrita: registrar evento, cancelar, avançar período, encerrar (incluindo W.O.)
- [ ] Testes cobrindo trava do jogo, permissões, recálculo de placar e **transições por fase** (liga × mata-mata jogo único × ida e volta)
- [ ] Súmula mostrando só os tipos de evento da modalidade; campos de jogador conforme o tipo
- [ ] Controle de período guiado pela fase: o app só oferece "Prorrogação" ou "Pênaltis" quando a regra permite
- [ ] Futsal: substituições volantes ilimitadas e contador de faltas acumuladas
- [ ] **Resiliência:** fila de envio com repetição, chave de idempotência por evento (no backend também), aviso de "sem conexão"
- [ ] Feedback tátil (haptics) ao registrar evento no mobile

**Dev 4: escalação**
- [ ] API: candidatos (`lineup_candidates`) e salvar escalação (`save_lineup`) com as regras da modalidade
- [ ] Tela de escalação com a formação em campo do número de jogadores da modalidade (portar `formation.py` / `lineup.js`)
- [ ] Mobile: seleção por toque e arrastar para reordenar

**Dev 2: geradores e avanço de fase (backend)**
- [ ] `LeagueFormat.generate_fixtures`: método do círculo, folgas, equilíbrio de mando, returno espelhado. Testes de propriedade: todos se enfrentam exatamente N vezes
- [ ] `KnockoutFormat.generate_fixtures`: chave com seeds, *byes* e disputa de 3º lugar opcional
- [ ] `qualified(stage)`: N primeiros por grupo, melhores 3ºs, cruzamentos (1A×2B, ranking geral, sorteio)
- [ ] API: gerar tabela (com **pré-visualização antes de confirmar**), encerrar fase, avançar classificados com ajuste manual

**Pronto quando:** um jogo de liga e um **confronto de ida e volta decidido nos pênaltis** forem conduzidos só pelo app (incluindo um teste com modo avião no meio), além de um jogo de **futsal**, com outra pessoa acompanhando na web. Depois disso, migrar `/matches/<id>/sheet/`, `/lineup/` e `/accounts/officials/` no Nginx.

---

### Fase 3: Administração e push (S7–S9)

**Dev 2: assistente de campeonato e inscrições (C2, A2)**
- [ ] Assistente em etapas: dados gerais → modalidade (regras pré-preenchidas e editáveis) → preset de formato → configuração das fases → inscrição de times → pré-visualização da tabela/chave → confirmar
- [ ] Editor de fases para o preset "Personalizado"
- [ ] Inscrição de jogadores por time, respeitando o limite do campeonato
- [ ] Mobile: o mesmo assistente com uma etapa por tela

**Dev 3: gestão de jogos e avanço de fase (A1, C3)**
- [ ] Edição dos jogos gerados: data, horário e estádio (em lote por rodada), designação de mesários
- [ ] Tela "Encerrar fase": classificados sugeridos pelo motor, ajuste manual, sorteio com registro e geração da fase seguinte
- [ ] Ajustes da súmula a partir do uso real na Fase 2

**Dev 4: modalidades e cadastros básicos (C1, A3)**
- [ ] API e telas de modalidades: regras e tipos de evento disponíveis
- [ ] API e telas de times, jogadores, estádios e cidades: listas com busca, formulários, upload de escudo e foto (`expo-image-picker` no mobile)
- [ ] Componentes de formulário no design system: validação com zod, upload de imagem, seletor de data e hora, combobox com busca

**Dev 1: mesários, marca e push (A4, N1)**
- [ ] API e telas de cadastro de mesários e de configuração da marca
- [ ] Backend de push: `DeviceToken` anônimo com campeonatos e times seguidos; envio pela Expo Push API via `transaction.on_commit`
- [ ] App: permissão, preferências (gols, início e fim, avanço de fase) e abrir o jogo ao tocar na notificação

**Pronto quando:** um administrador conseguir criar do zero, **pela web e pelo app**, (a) um campeonato de pontos corridos de futebol de campo em turno e returno e (b) uma copa de futsal com grupos e mata-mata, conduzi-los até o campeão com avanço de fase, e o torcedor receber os pushes.

---

### Fase 4: Lançamento (S10)

**Dev 1**
- [ ] Publicação na App Store e na Google Play: ícones, splash, capturas, política de privacidade, textos
- [ ] EAS Update configurado; Sentry na web, no mobile e no Django

**Dev 2**
- [ ] Remover os campos antigos (`Match.stage`, classificação em `ChampionshipTeam`, pontuação no `Championship`) com migration final
- [ ] Documentação do motor para quem for criar novos formatos

**Dev 3**
- [ ] Remover templates, views HTML e JS antigos (`static/js/*.js`). A recuperação de senha por e-mail e o Django Admin continuam
- [ ] Remover rotas antigas do Nginx e do `config/urls.py`

**Dev 4**
- [ ] Auditoria de acessibilidade, modo escuro e performance (Lighthouse ≥ 90, tempo de abertura do app)
- [ ] Suíte E2E completa rodando no CI

**Pronto quando:** os apps estiverem publicados, a web nova servindo 100% das rotas e nenhum template de front restante.

---

## 6. Riscos e como mitigar

| Risco | Mitigação |
|---|---|
| Motor de competições crescer demais | Escopo da v1 fechado (seção 2.4); formatos novos entram como novas classes `StageFormat`, sem mexer nas existentes |
| Migração dos dados alterar classificações já publicadas | Golden tests antes da mudança; migração testada em cópia do banco de produção |
| Mudança no modelo quebrar a API em construção | Motor desenhado e aprovado na S1, contrato publicado na S2, antes das telas que dependem dele |
| Dev 2 virar gargalo | Design system e cliente da API saíram dele; Dev 3 cuida da parte do motor ligada à partida |
| Revisão da App Store atrasar o lançamento | Contas criadas na S1; TestFlight desde a Fase 1; primeira submissão na Fase 3 |
| Internet ruim no estádio | Fila offline com idempotência; teste em campo antes de liberar |
| Paridade web/mobile se perder | A definição de pronto exige as duas plataformas, dois formatos e duas modalidades |

---

## 7. Decisões em aberto

- [ ] **Contas para torcedor?** Recomendação: começar sem e reavaliar após o lançamento.
- [ ] **Hospedagem do Next.js:** no mesmo servidor, atrás do Nginx atual, ou na Vercel.
- [ ] **Push na web** (Web Push) entra no escopo ou fica só no mobile?
- [ ] **Suspensão por cartões:** vale por campeonato inteiro ou zera em alguma fase (comum em mata-mata)? Se variar, vira configuração da fase.
- [ ] **Modalidades iniciais:** quais criar já na migração (campo, society, futsal?) e com quais regras oficiais.
