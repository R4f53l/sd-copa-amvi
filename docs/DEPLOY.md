# Deploy em produção — Copa AMVI

Guia para colocar o sistema no ar numa máquina virtual gratuita, com domínio próprio e HTTPS.

## Arquitetura

```
Internet ──▶ Nginx :80/:443 ──▶ Daphne :8000 (Django: HTTP + WebSocket)
              │  HTTPS (Let's Encrypt)    │
              │  /static/ e /media/       ├──▶ PostgreSQL 16
              │                           └──▶ Redis 7 (Channels + cache)
           certbot (renova o certificado)   backup (pg_dump diário)
```

Tudo roda com Docker Compose (`docker-compose.prod.yml`):

| Serviço | Imagem | Função |
|---|---|---|
| `web` | `Dockerfile` do projeto | Django servido pelo Daphne. Aplica as migrations ao iniciar |
| `db` | `postgres:16-alpine` | Banco de dados (volume `postgres_data`) |
| `redis` | `redis:7-alpine` | Camada do Channels (tempo real) e cache |
| `nginx` | `nginx:1.27-alpine` | HTTPS, arquivos estáticos e de mídia, proxy do WebSocket (`/ws/`) |
| `certbot` | `certbot/certbot` | Renova o certificado HTTPS a cada 12 h, quando faltam menos de 30 dias para vencer |
| `backup` | `postgres:16-alpine` | `pg_dump` diário em `./backups/`, mantendo 7 dias |

Arquivos de apoio ficam em `deploy/`: a configuração do Nginx (`deploy/nginx/`) e os scripts (`deploy/scripts/`).

---

## 1. Criar a máquina virtual

Qualquer VM Linux com 1 GB de RAM serve. Opções gratuitas:

- **Google Cloud `e2-micro`** (gratuita permanente nas regiões `us-west1`, `us-central1` e `us-east1`), com disco *standard* de 30 GB.
- **AWS `t3.micro`** (gratuita por 12 meses).
- **Oracle Cloud Always Free** (VM ARM com até 24 GB; a imagem é multiplataforma).

Na criação:

1. Escolha **Ubuntu 24.04 LTS**.
2. Libere as portas **80 e 443** no firewall (no GCP, marque "Permitir tráfego HTTP/HTTPS").
3. Reserve um **IP externo estático**, para o DNS não quebrar se a VM reiniciar.

### Preparar o servidor

```bash
# Docker e o plugin compose
curl -fsSL https://get.docker.com | sudo sh
sudo usermod -aG docker $USER   # saia e entre de novo no SSH

# Swap de 2 GB: com 1 GB de RAM, o build da imagem e o Postgres ficam no limite
sudo fallocate -l 2G /swapfile && sudo chmod 600 /swapfile
sudo mkswap /swapfile && sudo swapon /swapfile
echo '/swapfile none swap sw 0 0' | sudo tee -a /etc/fstab
```

## 2. Domínio e DNS

1. Registre o domínio (ex.: `copaamvi.com.br` no Registro.br, cerca de R$ 40/ano). Se o professor aceitar subdomínio gratuito, um serviço como DuckDNS (`copaamvi.duckdns.org`) também funciona.
2. Crie um registro **A** apontando o domínio para o IP estático da VM.
3. Confira a propagação antes de seguir: `dig +short copaamvi.com.br` deve mostrar o IP da VM.

## 3. Configurar o projeto no servidor

```bash
git clone https://github.com/R4f53l/sd-copa-amvi.git
cd sd-copa-amvi
cp .env.production.example .env
nano .env
```

Preencha no `.env`:

| Variável | O que colocar |
|---|---|
| `SECRET_KEY` | Gere com `python3 -c "import secrets; print(secrets.token_urlsafe(50))"` |
| `ALLOWED_HOSTS` | O domínio, ex.: `copaamvi.com.br` |
| `CSRF_TRUSTED_ORIGINS` | O domínio com `https://`, ex.: `https://copaamvi.com.br` |
| `DOMAIN` | O domínio, usado pelo Nginx e pelo certificado |
| `LETSENCRYPT_EMAIL` | E-mail que recebe os avisos do Let's Encrypt |
| `POSTGRES_PASSWORD` | Uma senha forte (o banco não fica exposto, mas não use a padrão) |
| `EMAIL_URL` | SMTP real (veja a seção [E-mail](#5-e-mail-smtp-real)) |

## 4. Primeira subida com HTTPS

```bash
# Constrói a imagem e sobe banco, Redis e Django
docker compose -f docker-compose.prod.yml up -d --build db redis web

# Emite o certificado HTTPS e sobe o Nginx
# Para simular a emissão antes, use STAGING=1 sh deploy/scripts/init-letsencrypt.sh
sh deploy/scripts/init-letsencrypt.sh

# Sobe o restante (renovação do certificado e backup)
docker compose -f docker-compose.prod.yml up -d
```

Na primeira emissão, deixe a porta 80 livre para o Certbot. O modo `STAGING=1` testa o desafio sem salvar o certificado. A execução normal sobe o Nginx após a emissão. Se já houver arquivos do Certbot para o domínio, o script preserva esses arquivos e encerra. As renovações usam o Nginx em execução.

Depois, faça a carga inicial descrita em [`docs/MIGRACAO.md`](MIGRACAO.md) (superusuário, municípios e dados).

Confira:

- `https://SEU_DOMINIO/` abre a página inicial;
- `https://SEU_DOMINIO/healthz/` responde `{"status": "ok", "database": true}`;
- `docker compose -f docker-compose.prod.yml ps` mostra todos os serviços `running` e o `web` como `healthy`.

## 5. E-mail (SMTP real)

A recuperação de senha e os avisos de erro usam o `EMAIL_URL`. Opções gratuitas:

- **Brevo** (300 e-mails/dia): crie a conta, gere uma *SMTP key* e use `smtp+tls://LOGIN:CHAVE@smtp-relay.brevo.com:587`. Valide o remetente (`DEFAULT_FROM_EMAIL`) no painel da Brevo.
- **Gmail**: ative a verificação em duas etapas, crie uma *senha de app* e use `smtp+tls://voce%40gmail.com:SENHA_DE_APP@smtp.gmail.com:587`.

Caracteres especiais no usuário ou na senha precisam ser codificados para URL (`@` vira `%40`).

Para testar o envio sem passar pela tela:

```bash
docker compose -f docker-compose.prod.yml exec web \
  python manage.py sendtestemail seu-email@exemplo.com
```

## 6. Atualizar o sistema (novo deploy)

```bash
cd sd-copa-amvi
git pull
docker compose -f docker-compose.prod.yml up -d --build web
```

O container novo aplica as migrations e copia os arquivos estáticos ao iniciar. A troca leva alguns segundos de indisponibilidade, o que é aceitável para o projeto.

## 7. Backup e restauração

O serviço `backup` grava um dump por dia em `./backups/copa_amvi-AAAAMMDD-HHMMSS.sql.gz` e apaga os com mais de `BACKUP_KEEP_DAYS` dias (padrão 7).

```bash
# Backup manual, agora
docker compose -f docker-compose.prod.yml exec backup \
  sh /backup.sh "/backups/manual-$(date +%Y%m%d-%H%M%S).sql.gz"

# Restaurar (pede confirmação e substitui o banco atual)
sh deploy/scripts/restore.sh backups/copa_amvi-20261201-030000.sql.gz
```

Os backups ficam no mesmo disco da VM. Para não perder tudo junto com ela, copie-os de vez em quando para fora, por exemplo com `scp` para o seu computador.

## 8. Monitoramento e logs

- **Logs**: todos os serviços escrevem na saída padrão.
  ```bash
  docker compose -f docker-compose.prod.yml logs -f web      # Django
  docker compose -f docker-compose.prod.yml logs -f nginx    # acessos
  docker compose -f docker-compose.prod.yml logs backup      # backups
  ```
  O nível do log do Django é controlado por `LOG_LEVEL` (padrão `INFO`).
- **Erros 500 por e-mail**: preencha `ADMINS` no `.env` com um ou mais e-mails, separados por vírgula.
- **Saúde**: `/healthz/` responde 200 quando o Django alcança o banco e 503 quando não alcança. O Docker usa essa rota no `HEALTHCHECK` da imagem.
- **Monitor externo (recomendado)**: cadastre `https://SEU_DOMINIO/healthz/` no [UptimeRobot](https://uptimerobot.com/) (gratuito, verifica a cada 5 min e avisa por e-mail se o site cair).
- **Recursos da VM**: `docker stats` mostra memória e CPU por serviço.

## 9. Segurança aplicada em produção

Com `DEBUG=False`, o `config/settings.py` ativa:

- redirecionamento para HTTPS e cookies de sessão e CSRF só por HTTPS;
- HSTS (`SECURE_HSTS_SECONDS`, padrão 1 hora; aumente para `31536000` depois que o HTTPS estiver estável);
- `X-Frame-Options: DENY`, `nosniff` e `Referrer-Policy: same-origin`;
- arquivos estáticos com hash no nome (`ManifestStaticFilesStorage`), servidos pelo Nginx com cache de 30 dias.

O CI roda `python manage.py check --deploy` com essas configurações a cada PR.

## Problemas comuns

| Sintoma | Causa provável |
|---|---|
| `400 Bad Request` | O domínio não está em `ALLOWED_HOSTS` |
| `403 CSRF verification failed` ao enviar formulários | Falta o domínio com `https://` em `CSRF_TRUSTED_ORIGINS` |
| O Nginx não sobe: `cannot load certificate` | O certificado ainda não foi emitido: rode `init-letsencrypt.sh` |
| `init-letsencrypt.sh` falha no desafio | O DNS ainda não aponta para a VM, ou a porta 80 está bloqueada no firewall |
| O build da imagem trava ou o container é morto (`OOMKilled`) | Falta de memória: confira se o swap está ativo (`free -h`) |
| O placar ao vivo não atualiza | Veja `logs web`; o `live.js` volta a consultar o servidor a cada 10 s se o WebSocket cair |
