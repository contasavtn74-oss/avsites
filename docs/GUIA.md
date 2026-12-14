# Guia de instalação, publicação e uso – Select Perfumes

Site oficial e catálogo de perfumes da **Select Perfumes – Importados**
(Rua Goiás, nº 21 – São José da Laje/AL), com painel administrativo exclusivo do dono.

> *O aroma perfeito para cada momento.*

- **Backend:** 100% Python, com Django 5.2
- **Frontend:** HTML5, CSS3 e JavaScript leve (templates do Django, sem frameworks)
- **Banco:** SQLite no desenvolvimento e PostgreSQL em produção
- **Imagens:** Pillow (otimização automática no upload)
- **Mobile first:** pensado primeiro para o celular

---

## 1. Estrutura de pastas

```
avsites/
├── manage.py                  # comandos do Django
├── requirements.txt           # dependências (só Python)
├── .env.example               # modelo das variáveis sensíveis
├── build.sh                   # build do Render
├── render.yaml                # deploy automático no Render (site + PostgreSQL)
├── railway.json / Procfile    # deploy no Railway
│
├── config/                    # configurações do projeto
│   ├── settings.py            # lê tudo do .env (SECRET_KEY, banco, URL do painel...)
│   ├── urls.py                # rotas principais + sitemap + robots
│   └── wsgi.py / asgi.py
│
├── core/                      # site institucional
│   ├── models.py              # Banner (início) e SiteConfig (dados da loja)
│   ├── views.py               # Início, Sobre, Contato, robots.txt, 404/500
│   ├── images.py              # otimização automática de imagens (Pillow)
│   ├── context_processors.py  # dados da loja em todas as páginas
│   ├── templatetags/store_tags.py   # filtro de moeda R$, URLs absolutas
│   ├── management/commands/seed_demo.py  # 6 perfumes de exemplo
│   └── demo_media/            # fotos ilustrativas dos perfumes de exemplo
│
├── catalog/                   # catálogo de perfumes
│   ├── models.py              # Category, Brand, Perfume, PerfumeImage
│   ├── views.py               # catálogo (filtros/busca) e página do produto
│   ├── sitemaps.py            # sitemap.xml
│   └── tests.py               # testes automáticos
│
├── dashboard/                 # painel do dono (URL secreta)
│   ├── models.py              # LoginAttempt (limite de tentativas de login)
│   ├── decorators.py          # só o dono (is_staff) acessa
│   ├── forms.py               # formulários (várias fotos por perfume)
│   ├── views.py               # perfumes, categorias, marcas, banners, configurações
│   └── urls.py
│
├── templates/                 # HTML
│   ├── base.html, 404.html, 500.html
│   ├── partials/              # cabeçalho, rodapé, card de produto, ícones
│   ├── core/                  # home.html, about.html, contact.html
│   ├── catalog/               # list.html, detail.html
│   └── dashboard/             # telas do painel
│
└── static/
    ├── css/site.css           # visual do site (preto, chocolate e dourado)
    ├── css/painel.css         # visual do painel
    ├── js/site.js             # menu, busca, filtros, banners, galeria, animações
    ├── js/painel.js           # liga/desliga com um clique, prévia de fotos
    └── img/                   # logo.png, favicon.png, og-default.jpg, fachada
```

---

## 2. Rodar no seu computador (passo a passo)

Pré-requisito: **Python 3.11 ou mais novo** ([python.org](https://www.python.org/downloads/)).

```bash
# 1) Entre na pasta do projeto
cd avsites

# 2) Crie e ative um ambiente virtual
python -m venv .venv
# Windows:
.venv\Scripts\activate
# Mac/Linux:
source .venv/bin/activate

# 3) Instale as dependências
pip install -r requirements.txt

# 4) Crie o arquivo de configuração
cp .env.example .env        # no Windows: copy .env.example .env
#    (abra o .env e deixe DEBUG=True para desenvolvimento)

# 5) Crie o banco de dados
python manage.py migrate

# 6) Cadastre os 6 perfumes de exemplo, categorias, marcas e banners
python manage.py seed_demo

# 7) Crie o login do dono
python manage.py createsuperuser

# 8) Ligue o site
python manage.py runserver
```

Acesse:
- Site: http://127.0.0.1:8000
- Painel: http://127.0.0.1:8000/painel-select/ (ou o valor de `ADMIN_URL` no `.env`)

Para rodar os testes automáticos: `python manage.py test`

Para gerar uma `SECRET_KEY` nova:
```bash
python -c "import secrets; print(secrets.token_urlsafe(50))"
```

---

## 3. Publicar no Render (com PostgreSQL)

1. Envie este projeto para um repositório no GitHub.
2. Crie uma conta em [render.com](https://render.com) e conecte seu GitHub.
3. Clique em **New → Blueprint** e escolha o repositório. O Render lê o
   arquivo `render.yaml` e cria **o site e o banco PostgreSQL** sozinho.
4. Ele vai pedir duas variáveis:
   - `ADMIN_URL`: o endereço secreto do painel, ex.: `gestao-select-8241`
   - `SITE_URL`: o endereço do site, ex.: `https://select-perfumes.onrender.com`
5. Aguarde o deploy terminar (alguns minutos).
6. Crie o login do dono: no Render, abra o serviço → **Shell** e rode
   `python manage.py createsuperuser`.
   *(Alternativa: crie as variáveis `DJANGO_SUPERUSER_USERNAME`, `DJANGO_SUPERUSER_PASSWORD`
   e `DJANGO_SUPERUSER_EMAIL` e faça um novo deploy; depois apague a variável da senha.)*
7. Depois do primeiro deploy, troque `SEED_DEMO` para `False` se não quiser mais os exemplos.

**Fotos enviadas pelo painel (importante):** no Render, os arquivos do servidor são
apagados a cada novo deploy. Escolha uma opção:
- **Disco persistente (plano pago do Render):** em *Disks*, adicione um disco montado em
  `/var/data` e crie a variável `MEDIA_ROOT=/var/data/media` (com `SERVE_MEDIA=True`).
- **Cloudflare R2 ou Amazon S3 (recomendado, tem plano gratuito):** crie um bucket e
  preencha `USE_S3=True`, `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`,
  `AWS_STORAGE_BUCKET_NAME`, `AWS_S3_ENDPOINT_URL` e (opcional) `AWS_S3_CUSTOM_DOMAIN`.

**Domínio próprio** (ex.: `selectperfumes.com.br`): adicione em *Settings → Custom Domains*
e inclua o domínio em `ALLOWED_HOSTS` e `CSRF_TRUSTED_ORIGINS=https://selectperfumes.com.br`.

## 4. Publicar no Railway (com PostgreSQL)

1. Em [railway.app](https://railway.app), clique em **New Project → Deploy from GitHub repo**.
2. No projeto, clique em **+ New → Database → PostgreSQL**.
3. No serviço do site, aba **Variables**, adicione:
   - `DATABASE_URL` = `${{Postgres.DATABASE_URL}}`
   - `SECRET_KEY` = (uma chave longa e aleatória)
   - `DEBUG` = `False`
   - `ADMIN_URL` = seu endereço secreto do painel
   - `SITE_URL` = `https://<seu-app>.up.railway.app`
   - `SEED_DEMO` = `True` (no primeiro deploy)
   - `SERVE_MEDIA` = `True`
4. Em **Settings → Networking**, clique em **Generate Domain**.
5. Para as fotos não sumirem: **+ New → Volume**, monte em `/data` e crie
   `MEDIA_ROOT=/data/media` (ou use R2/S3 como explicado acima).
6. Crie o login do dono pelo terminal do Railway (`railway run python manage.py createsuperuser`)
   ou com as variáveis `DJANGO_SUPERUSER_*`.

O `railway.json` já roda as migrações e inicia o gunicorn.

---

## 4.1 Publicar a vitrine no Netlify (versão estática)

O Netlify só hospeda sites estáticos (HTML, CSS e imagens) e **não roda Django**.
Por isso o projeto gera uma **versão estática do site público**: durante o build,
o próprio Django desenha cada página e o Netlify só entrega os arquivos.

**Funciona:** início, catálogo (filtros, busca e ordenação no navegador), Promoções,
páginas dos perfumes, Sobre, Contato, botão do WhatsApp, mapa, sitemap e Open Graph.

**Não funciona:** o painel do dono, que precisa de servidor e banco. A versão do Netlify mostra os
**perfumes de demonstração**, e as promoções com data só vencem quando o site é gerado de novo.
Para a loja de verdade, com painel, use o Render ou o Railway (seções 3 e 4).

Passo a passo:
1. Entre em [app.netlify.com](https://app.netlify.com) → **Add new site → Import an existing project → GitHub**.
2. Escolha o repositório e a branch `main`.
3. O Netlify lê o `netlify.toml` sozinho (build `bash netlify-build.sh`, pasta `dist`). Clique em **Deploy**.
4. Em 2 ou 3 minutos o site estará em `https://<nome>.netlify.app`. O nome pode ser trocado em
   *Site configuration → Change site name*.

A cada `git push` na `main`, o Netlify gera e publica o site de novo sozinho.

Para gerar a versão estática no seu computador: `python manage.py export_static --out dist --url https://seusite.netlify.app`

---

## 5. Guia do dono: como usar o painel

### Primeiro acesso
1. Quem publicar o site cria o seu login com `python manage.py createsuperuser`
   (escolha um usuário e uma **senha forte**: letras, números e símbolos).
2. Abra `https://seusite.com/SEU-ENDERECO-SECRETO/` no celular ou no computador.
   **Guarde esse endereço só com você.** Ele não aparece em nenhum lugar do site.
3. Entre com usuário e senha. Depois de 5 senhas erradas, o acesso fica bloqueado
   por 15 minutos, como proteção.
4. Para trocar a senha depois: menu **Trocar senha**.

### Dia a dia
| Quero... | Onde |
|---|---|
| Cadastrar perfume | **+ Novo perfume** (ou o botão dourado **+** no celular) |
| Colocar várias fotos | No cadastro, toque em **Toque para escolher fotos** e selecione várias |
| Mudar a foto principal | Na edição, toque em **Tornar principal** na foto |
| Marcar Esgotado/Disponível | Em **Perfumes**, toque na etiqueta verde/vermelha. A mudança vale na hora |
| Destacar na página inicial | Toque em **Lançamento** ou **Mais vendido** (fica dourado) |
| Colocar em promoção | Em **Perfumes**, toque em **% Promoção** no perfume, escolha o desconto (5%, 10%, 15%...) ou digite o preço. Se quiser, escolha até quando vale (**Só hoje**, **Até domingo**, **7 dias**, **Fim do mês** ou uma data). No dia seguinte à data, o preço volta ao normal sozinho. Depois toque em **Aplicar promoção**. Também dá para fazer na edição do perfume, na seção **Promoção** |
| Tirar da promoção | Toque em **% Promoção** e depois em **Tirar da promoção** (ou desligue o interruptor na edição) |
| Onde o cliente vê as promoções | No site, em **Promoções** (menu e página inicial). A seção aparece sozinha quando existe ao menos uma promoção ativa e some quando não há nenhuma |
| Ver o que está em promoção | No início do painel, toque em **Em promoção**, ou filtre a lista por **Em promoção** |
| Esconder sem apagar | Edite e desligue **Visível no site** |
| Remover perfume | Ícone **✕** e depois confirme |
| Nova marca ou categoria | Menu **Marcas** / **Categorias** |
| Trocar banner do topo | Menu **Banners do início** (foto horizontal, de preferência 1920×1080) |
| Horário, WhatsApp, história e foto da fachada | Menu **Configurações** |

As fotos são reduzidas e comprimidas automaticamente, então pode enviar direto do celular.

**Fotos sem cortes:** a foto aparece **inteira e com o fundo do jeito que foi tirada**, dentro de
uma moldura (passe-partout chocolate com filete dourado). Foto horizontal, vertical ou quadrada:
as sobras são preenchidas com uma versão desfocada e escurecida da própria foto.
Não precisa recortar nem tirar o fundo.

### Trocar a logo
A logo atual em `static/img/logo.png` foi recortada da foto de perfil do Instagram.
Para usar o arquivo original em alta qualidade, substitua `static/img/logo.png`
(PNG quadrado com fundo transparente, 600×600 ou maior) e também `static/img/favicon.png`
(192×192). No cabeçalho e no rodapé, o nome "SELECT PERFUMES" é escrito em texto dourado
para ficar nítido em qualquer tela.

---

## 6. Segurança e qualidade

- Proteção **CSRF** em todos os formulários. Toda alteração de dados usa POST.
- Senhas guardadas com **hash PBKDF2** (padrão do Django) e validadores de senha forte.
- **Limite de tentativas de login** salvo no banco, por IP (5 erros = 15 min de bloqueio, configurável).
- Painel em **URL secreta** (`ADMIN_URL`). `/admin` não existe (o admin do Django nem está instalado).
  Visitantes logados que não são da equipe recebem 404. O endereço do painel **não** aparece
  no `robots.txt`, e as páginas do painel enviam `noindex` e `no-store`.
- Em produção: HTTPS obrigatório, cookies seguros, HSTS, `X-Frame-Options: DENY`, nosniff.
- Segredos só no `.env` / variáveis do servidor (o `.env` está no `.gitignore`).
- Uploads verificados pelo Pillow (só JPG, PNG e WebP, até 12 MB), redimensionados e sem metadados EXIF.
- **SEO:** título e meta descrição por página, Open Graph (prévia no WhatsApp e Instagram),
  dados estruturados de produto (schema.org), `sitemap.xml`, `robots.txt` e URLs amigáveis.

---

## 7. Observações sobre os dados de exemplo

O comando `seed_demo` cadastra 6 perfumes (Asad, Yara, Khamrah, Club de Nuit Intense Man,
212 VIP Black e Kit Presente Select), com preços e **fotos ilustrativas** geradas para a
demonstração. Troque pelas fotos e preços reais pelo painel antes de divulgar o site.

---

## 8. Tecnologias

Python 3 · Django 5.2 · Pillow · PostgreSQL / SQLite · gunicorn · WhiteNoise ·
python-dotenv · dj-database-url · django-storages (opcional).

**O projeto não usa Java:** nenhum arquivo `.java`, `.jar`, `.class`, Maven/Gradle ou
dependência Java. O backend é 100% Python/Django, e o frontend usa apenas
HTML, CSS e JavaScript (navegador), que é uma linguagem diferente de Java.
