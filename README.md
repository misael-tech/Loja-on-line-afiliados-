# Loja de Afiliados (Django)

Vitrine de produtos de afiliados (Shopee, Amazon, Mercado Livre e outras lojas) feita com Django.
Os produtos são cadastrados manualmente no Django Admin; cada clique em **"Ver oferta"** é registrado
e o visitante é redirecionado ao link de afiliado.

- **Banco:** Supabase PostgreSQL (SQLite em desenvolvimento)
- **Imagens:** Supabase Storage via API S3-compatível (disco local em desenvolvimento)
- **Hospedagem:** Render (Web Service + gunicorn + WhiteNoise)

> **Nome provisório:** a loja se chama "Achados da Vez" até o nome definitivo ser escolhido.
> Para mudar, altere apenas as variáveis `SITE_NAME` e `SITE_TAGLINE` (veja abaixo), sem mexer no código.

## Nome e slogan da loja (`SITE_NAME` e `SITE_TAGLINE`)

| Variável | Padrão | Onde aparece |
|---|---|---|
| `SITE_NAME` | `Achados da Vez` | Cabeçalho, rodapé, título das páginas, Open Graph, páginas institucionais |
| `SITE_TAGLINE` | `Seleção de ofertas de várias lojas, num só lugar.` | Home, rodapé e meta description |

- **Local:** edite no arquivo `.env`.
- **Produção:** altere no painel do Render (*Environment*) e faça um novo deploy/restart. Não é preciso alterar o código.

## Estrutura

| Pasta | Função |
|---|---|
| `config/` | Projeto Django; `settings/base.py`, `dev.py` e `prod.py` |
| `catalog/` | Categorias, produtos, páginas da vitrine (home, lista, busca, detalhe) |
| `tracking/` | Redirecionamento `/ir/<slug>/` e registro de cliques |
| `core/` | Páginas institucionais, health check, sitemap, robots, `check_storage` |
| `templates/`, `static/` | HTML e CSS (mobile-first) |

## Rodando localmente (sem nenhuma credencial externa)

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env            # opcional em dev
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

- Loja: http://localhost:8000/
- Admin: http://localhost:8000/painel-admin/ (cadastre categorias e produtos)
- Testes: `python manage.py test`

### Dados de demonstração (opcional)

```bash
python manage.py seed_demo            # cria categorias e produtos fictícios (não duplica ao repetir)
python manage.py seed_demo --clear    # remove SOMENTE os dados de demonstração
```

- Só roda quando você executa o comando; **nunca** é chamado pelo `build.sh`, pelo Render ou pelas migrations.
- Recusa criar dados com `DEBUG=False` (produção), a menos que use `--allow-production`.
- Tudo é identificável como demonstração: título `[DEMO] ...`, slug `demo-...`, link `https://example.com/demo/...`
  (domínio reservado que não leva a nenhuma loja) e imagem com o texto "DEMONSTRAÇÃO".
- `--clear` só apaga itens que cumprem **todos** esses critérios (e suas imagens e cliques). Produtos reais nunca são tocados.
  Pode ser usado em produção para limpar uma demonstração.

Em desenvolvimento usa-se SQLite (`db.sqlite3`) e as imagens ficam em `media/` — ambos ignorados pelo Git.

## Variáveis de ambiente

Veja [`.env.example`](.env.example): ele documenta separadamente **local** e **produção**.

- Local: arquivo `.env` (ignorado pelo Git).
- Produção: **somente** no painel do Render (Environment). Nunca em arquivos do repositório.
- Em produção, se faltar uma variável obrigatória o app **se recusa a iniciar** (não roda de forma insegura).

## Passo a passo: Supabase (quando for criar o projeto)

1. Crie o projeto no Supabase. Escolha uma região próxima à do Render.
2. **Banco:** *Connect* → copie a string do **Session pooler** (porta 5432) → será o `DATABASE_URL`.
   Se a senha tiver caracteres especiais, aplique URL-encode.
3. **Storage:** crie um bucket **público** (ex.: `produtos`).
   Em *Storage → S3 Configuration* gere as chaves de acesso; anote endpoint e região.
4. Preencha as variáveis `SUPABASE_*` conforme `.env.example`.
5. (Opcional) Para validar o bucket a partir da sua máquina, com as variáveis no `.env` e `USE_SUPABASE_STORAGE=True`:
   `python manage.py check_storage`
6. Não use a chave `service_role` nem a API REST/Auth do Supabase: o Django é o dono do banco.
   As tabelas criadas pelo Django nascem sem RLS; por isso o `build.sh` executa `python manage.py enable_rls`
   (idempotente) após as migrations, bloqueando o acesso pela API pública (`anon key`). Opcionalmente, desative a
   *Data API* em *Project Settings → Data API* para fechar de vez essa porta.

## Passo a passo: Render (quando for publicar)

1. *New → Web Service* (ou *Blueprint* usando `render.yaml`), apontando para este repositório.
2. Build: `./build.sh` — Start: `gunicorn config.wsgi:application` (já definidos no `render.yaml`).
3. Health check: `/healthz`.
4. Preencha as variáveis de ambiente listadas no `.env.example` (seção produção).
5. Primeiro acesso ao admin: crie o superusuário de uma destas formas:
   - rodando `createsuperuser` na sua máquina com `DATABASE_URL` apontando para o Supabase; ou
   - definindo temporariamente `DJANGO_SUPERUSER_USERNAME/EMAIL/PASSWORD` no Render (o `build.sh` cria o usuário) e **removendo-as depois**.
6. Depois de validar o HTTPS, aumente `SECURE_HSTS_SECONDS` (ex.: 31536000).

## Checklist do primeiro deploy

1. Faça o merge do Pull Request na `main` (ou aponte o Render para a branch `feature/initial-store`).
2. **Supabase:** crie o projeto → copie a URL do *Session pooler* → crie o bucket **público** `produtos` → gere as chaves S3.
3. **Render:** *New → Web Service* → conecte o repositório e escolha a branch.
   - Runtime: Python · Build: `./build.sh` · Start: `gunicorn config.wsgi:application --bind 0.0.0.0:$PORT`
   - Health check path: `/healthz`
4. Variáveis de ambiente **obrigatórias** (valores no `.env.example`):
   `DJANGO_SETTINGS_MODULE=config.settings.prod`, `PYTHON_VERSION=3.12.8`, `SECRET_KEY`, `DATABASE_URL`,
   `SUPABASE_S3_ENDPOINT`, `SUPABASE_S3_REGION`, `SUPABASE_BUCKET`, `SUPABASE_S3_ACCESS_KEY_ID`,
   `SUPABASE_S3_SECRET_ACCESS_KEY`, `SUPABASE_PUBLIC_MEDIA_URL`.
   `ALLOWED_HOSTS` e `CSRF_TRUSTED_ORIGINS` só são necessárias com domínio próprio.
5. Para criar o administrador, defina temporariamente `DJANGO_SUPERUSER_USERNAME`, `DJANGO_SUPERUSER_EMAIL` e
   `DJANGO_SUPERUSER_PASSWORD`, faça o deploy e **remova essas variáveis** em seguida.
6. Acesse `https://<seu-servico>.onrender.com/painel-admin/`, cadastre uma categoria e um produto **com imagem**
   (confirma o upload no Supabase Storage) e teste o botão "Ver oferta" (confirma o tracking).
7. Se o build falhar, leia o log do Render: variáveis ausentes são apontadas pelo nome.

> No plano gratuito do Render o serviço "dorme" após inatividade (primeiro acesso demora ~1 min) e não há Shell.

## Tracking de cliques e privacidade

- Links de produto apontam para `/ir/<slug>/`, que registra o clique e responde com redirect 302.
- Bots (Googlebot etc.) não são contados; cliques repetidos do mesmo visitante em 30 s são ignorados.
- **Não se armazena o IP**: guarda-se apenas um hash diário anônimo, o navegador e a origem.
- Relatórios: Admin → *Produtos* (coluna "cliques", ordenável) e Admin → *Cliques* (por data/produto).
- A página `/privacidade/` é um modelo; revise com um profissional jurídico antes de operar comercialmente.

## Segurança

Links de afiliado só aceitam `http/https`; uploads de imagem são validados (formato real e máx. 5 MB) e
renomeados aleatoriamente; produção força HTTPS, cookies seguros, HSTS e `DEBUG=False`; o link de afiliado
real não aparece no HTML (somente `/ir/...`); segredos nunca são versionados (há testes que verificam isso).
