# Roteiro da demonstração — Copa AMVI

Demonstração ao vivo para a apresentação final (Entrega IV, 30 minutos no total).
Cerca de **13 minutos de demonstração**; o restante fica para os slides e perguntas.

Cada passo indica o **requisito da disciplina** que ele comprova.

> Roteiro revisado em 30/11/2026, depois dos PRs #11 a #15 (classificação automática, tempo real por WebSocket, controle da partida e nova interface).

---

## Preparação (antes da apresentação)

### Dados

**No servidor de produção** as migrations rodam sozinhas quando o contêiner `web` inicia. Os demais comandos rodam dentro dele:

```bash
docker compose -f docker-compose.prod.yml exec web python manage.py seed_demo
docker compose -f docker-compose.prod.yml exec web python manage.py import_ibge_cities
docker compose -f docker-compose.prod.yml exec web python manage.py createsuperuser
```

**Localmente** (ensaio):

```bash
python manage.py migrate
python manage.py seed_demo            # 8 times em 2 grupos, 2 jogos encerrados, 1 agendado
python manage.py import_ibge_cities   # municípios do PI (API do IBGE)
python manage.py createsuperuser
```

O `seed_demo` já deixa a Copa AMVI 2026 **em andamento** e o usuário `mesario` designado para os jogos.

**As datas são relativas ao dia em que o seed roda**, então não é preciso ajustar nada à mão:

- os 2 jogos encerrados ficam nos dias anteriores;
- o **jogo da demonstração** (Oeiras × Picos, rodada 2) fica para **hoje, na próxima hora cheia**;
- os demais jogos agendados ficam nos próximos dias;
- o período do campeonato cobre de ~90 dias atrás até ~60 dias à frente.

**Rode o `seed_demo` no dia da apresentação** (de manhã, por exemplo). Se o servidor já tiver sido preparado antes, **rodar de novo é seguro**: nada é duplicado, os jogos ainda não disputados voltam a ficar a partir de hoje e os jogos já encerrados não mudam.

### Link da transmissão

No jogo da demonstração, preencha o **link da transmissão** com um vídeo do YouTube que permita incorporação. Abra o jogo para edição de um destes jeitos:

- **Pelo site:** súmula do jogo → botão **Editar jogo**; ou
- **Pelo admin:** `/admin/matches/match/` → **clique no nome do jogo** na primeira coluna. O menu "Ação" da lista só tem ações em lote (como remover); a edição é pelo link do nome.

Os estádios do `seed_demo` já têm **latitude e longitude**, necessárias para a previsão do tempo (conferir em `/admin/teams/stadium/`, se quiser).

A **situação do jogo não é editada no admin**: ela muda pelos botões de **Controle da partida** na súmula (passos 7 e 10).

### Janelas abertas

- **Janela A (torcedor):** aba anônima na página inicial.
- **Janela B (mesário):** logada como `mesario` / `mesario123`, na súmula do jogo agendado.
- **Janela C (opcional):** logada como administrador, para o admin e o Swagger.

---

## Roteiro

| # | Tempo | Onde | O que mostrar | Requisito |
|---|---|---|---|---|
| 1 | 1 min | A · `/` | Página inicial: campeonato em destaque, próximos jogos, últimos resultados. Trocar o idioma para **English** e voltar | Projeto web Django, **internacionalização** |
| 2 | 1 min | A · Campeonatos → Copa AMVI | Classificação **por grupo**, com critérios de desempate. Marcar a **estrela de um time favorito**: ele fica destacado mesmo sem login | **Sessões anônimas** |
| 3 | 30 s | A · Jogos | Filtros por **cidade**, rodada e situação; paginação | **Paginação**, consultas ao banco |
| 4 | 30 s | A · Times → um time | Página do time: campanha, elenco, artilheiros | Navegação entre módulos (apps) |
| 5 | 1 min | B · login | Entrar com senha errada (mensagem de erro) e depois certa. Mostrar **"Esqueceu a senha?"** e o e-mail chegando (console ou SMTP) | **Autenticação**, **recuperação de senha**, **envio de e-mail** |
| 6 | 1,5 min | B · Escalação | Tentar **12 titulares** (erro) e **salvar sem capitão** (erro "Escolha o capitão do time"); corrigir para 11 titulares + reservas + capitão | **Formulários**, **formsets**, **validação de dados**, **framework de mensagens** |
| 7 | 2 min | B + A lado a lado | Em B, **Controle da partida → 1º tempo** e registrar um **gol**. Em A (súmula do mesmo jogo), placar e lance a lance mudam **na hora**, sem recarregar | **Tempo real** (WebSocket com Django Channels + Redis), comunicação entre processos |
| 8 | 30 s | B | Cancelar o gol com motivo: o lance fica riscado e o placar volta, também na hora em A | Auditoria, regras na camada de serviço |
| 9 | 1 min | A · súmula | **Player do YouTube** incorporado e **previsão do tempo** do estádio | **Consumo de API externa** (Open-Meteo) |
| 10 | 1,5 min | B → A | Registrar de novo o gol e um **cartão**; em **Controle da partida**, clicar em **Intervalo → 2º tempo → Encerrar jogo**. Em A, abrir a **classificação**: pontos, vitórias e saldo já atualizados | Regra de negócio: **classificação automática** e suspensões por cartões |
| 11 | 30 s | A · Estatísticas | Artilharia, assistências e disciplina com os lances do jogo | Consultas agregadas |
| 12 | 1 min | C · `/admin/` | Admin customizado: jogo com escalação e lances como **inlines**, **fieldsets**, filtros; usuário com papel | **Customização do Admin** |
| 13 | 30 s | C · `/api/docs/` | Swagger: jogos, eventos, estatísticas e classificação em JSON | **Fornecer API** para outros sistemas |
| 14 | 30 s | terminal ou slide | `python manage.py import_ibge_cities --dry-run` | **Dados de governo** via API (IBGE) |

Ao longo do roteiro, aponte o **humanize** ("hoje", "há 2 minutos", "4.000 lugares").

**Extra, se sobrar tempo:** criar um jogo de **Semifinal** e tentar encerrá-lo empatado. O sistema exige prorrogação ou pênaltis, porque mata-mata precisa de um vencedor.

---

## Plano B

| Problema | Solução |
|---|---|
| Internet lenta ou fora do ar | A previsão do tempo some sozinha (a página não quebra). Use capturas de tela nos slides para o clima e o player |
| O vídeo não carrega | Use um link de outra plataforma (vira o botão "Assistir à transmissão") ou mostre capturas de tela |
| A atualização na hora não acontece | Se o WebSocket cair (ex.: Redis fora do ar), a página volta sozinha a consultar o servidor a cada 10 s. Em último caso, recarregue a janela A |
| O jogo já foi encerrado num ensaio | Um jogo encerrado não volta a ser agendado. Recrie o banco e rode o `seed_demo` (ver abaixo), ou crie outro jogo pelo painel (**Novo jogo**) e escale os times |
| Erro inesperado no servidor | Tenha a demonstração gravada em vídeo como reserva |

---

## Checklist final (no dia)

- [ ] Servidor no ar, com HTTPS e domínio
- [ ] **Redis** rodando no servidor e WebSocket testado pelo domínio (`wss://`): passo 7 com duas janelas
- [ ] `/healthz/` respondendo
- [ ] `seed_demo` rodado **no dia**: o jogo da demonstração aparece como **Hoje** e **Agendado** na página inicial
- [ ] Usuários `admin` e `mesario` com senhas conhecidas pelo apresentador
- [ ] E-mail de recuperação de senha testado no servidor
- [ ] Janelas A, B e C abertas
- [ ] Vídeo de reserva da demonstração

---

## Recriar os dados do zero (se um ensaio encerrar o jogo da demonstração)

Localmente:

```bash
docker compose down -v && docker compose up -d
python manage.py migrate
python manage.py seed_demo
python manage.py createsuperuser
```

No servidor, peça ao responsável pelo deploy (Dev 1): apagar o volume do banco apaga **todos** os dados de produção.
