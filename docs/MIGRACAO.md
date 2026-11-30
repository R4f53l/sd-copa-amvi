# Processo de migração e carga inicial — Copa AMVI

Este documento descreve como o banco de dados é criado, evoluído e populado, do zero até o sistema pronto para uso. Os mesmos passos valem para o desenvolvimento e para a produção; só muda o prefixo dos comandos:

| Ambiente | Prefixo |
|---|---|
| Desenvolvimento (venv local) | `python manage.py ...` |
| Produção (Docker Compose) | `docker compose -f docker-compose.prod.yml exec web python manage.py ...` |

---

## 1. Estrutura do banco (migrations)

O esquema é versionado com as migrations do Django, uma pasta por app:

| Migration | Conteúdo |
|---|---|
| `accounts/0001_initial` | Usuário customizado (`User`) com o papel: administrador ou mesário |
| `accounts/0002_superusers_are_admins` | **Dados:** superusuários existentes recebem o papel Administrador |
| `teams/0001_initial` | Cidades, estádios, times e jogadores |
| `championships/0001_initial` | Campeonatos, inscrições de times (`ChampionshipTeam`) e de jogadores |
| `matches/0001_initial` | Jogos, escalações, tipos e papéis de evento, eventos e participantes |
| `matches/0002_seed_event_types_and_roles` | **Dados:** catálogo de tipos de evento (gol, cartões, substituição…) e papéis (autor, assistência…) |
| `matches/0003_match_teams_message` | Ajuste da mensagem de validação dos times do jogo |

As migrations de dados fazem parte da carga inicial obrigatória: sem o catálogo de eventos, a súmula não funciona. Por isso ele não depende de nenhum comando manual.

### Aplicar

```bash
python manage.py migrate
python manage.py showmigrations   # confere: todas marcadas com [X]
```

Em produção, o container `web` roda `migrate` sozinho a cada inicialização (`deploy/scripts/entrypoint.sh`). Para desativar, defina `RUN_MIGRATIONS=0` no `.env`.

### Alterar o modelo

1. Altere `models.py`.
2. Gere a migration: `python manage.py makemigrations <app>`.
3. Revise o arquivo gerado e faça o commit junto com a alteração do modelo.
4. O CI falha se algum modelo mudou sem migration (`makemigrations --check`).

Regras da equipe:

- nunca edite uma migration que já está na `main`; crie uma nova;
- dados que o sistema precisa para funcionar (como o catálogo de eventos) vão numa migration de dados com `RunPython`, com a função inversa para permitir desfazer;
- antes de uma migration arriscada em produção, faça um backup manual (veja [`DEPLOY.md`](DEPLOY.md#7-backup-e-restauração)).

---

## 2. Carga inicial

Ordem recomendada, depois do `migrate`:

### 2.1 Administrador

```bash
python manage.py createsuperuser
```

O superusuário recebe automaticamente o papel **Administrador**. Os mesários são cadastrados depois, pelo próprio sistema (menu do administrador) ou pelo admin do Django.

### 2.2 Municípios do Piauí (API do IBGE)

```bash
python manage.py import_ibge_cities                  # 224 municípios do PI
python manage.py import_ibge_cities --dry-run        # só mostra o que faria
python manage.py import_ibge_cities --update-names   # corrige nomes já cadastrados
python manage.py import_ibge_cities --state CE       # outro estado
```

O comando consulta a API de localidades do IBGE (dados abertos do governo) e cria as cidades que faltam. Pode ser repetido sem duplicar registros.

### 2.3 Dados do campeonato

**Para demonstração e testes:**

```bash
python manage.py seed_demo
```

Cria cidades, estádios com coordenadas, times, jogadores, a Copa AMVI 2026, as inscrições, um jogo com escalação e eventos, e o usuário mesário `mesario`. Pode ser repetido: usa `get_or_create`.

> ⚠️ O `seed_demo` cria o mesário com uma senha conhecida. Em produção, troque essa senha no admin logo após a carga, ou desative o usuário depois da apresentação.

**Para os dados reais da Copa AMVI**, cadastre pelo sistema, nesta ordem (cada etapa depende da anterior):

1. Cidades (já importadas do IBGE) e **estádios**, com latitude e longitude para a previsão do tempo;
2. **Times**, com escudo, cidade e estádio;
3. **Jogadores**;
4. **Campeonato**, com o regulamento e as regras de pontuação e de cartões;
5. **Inscrição dos times** no campeonato (com o grupo);
6. **Inscrição dos jogadores** em cada time, com o número da camisa;
7. **Jogos** (tabela de confrontos) e designação dos mesários.

---

## 3. Recomeçar do zero

**Desenvolvimento:**

```bash
docker compose down -v      # apaga o volume do Postgres
docker compose up -d
python manage.py migrate
python manage.py createsuperuser
python manage.py import_ibge_cities
python manage.py seed_demo
```

**Produção:** não apague o volume. Restaure um backup (`deploy/scripts/restore.sh`) ou, se for mesmo recomeçar, faça um backup manual antes.

---

## 4. Migração dos dados entre ambientes

Para levar os dados do servidor para o computador (ou para outro servidor):

```bash
# No servidor: gera o dump
docker compose -f docker-compose.prod.yml exec backup \
  sh -c 'pg_dump --no-owner --clean --if-exists | gzip > /backups/export.sql.gz'

# No computador: copia e restaura no Postgres do docker compose de desenvolvimento
scp usuario@servidor:sd-copa-amvi/backups/export.sql.gz .
gunzip -c export.sql.gz | docker compose exec -T db psql -U copa_amvi -d copa_amvi
```

As imagens enviadas (escudos, fotos e regulamentos) ficam no volume `media_files` e não vão no dump. Para copiá-las:

```bash
docker compose -f docker-compose.prod.yml cp web:/app/media ./media
```
