<div align="center">

<img src="static/img/logo.png" alt="Select Perfumes" width="140">

# Select Perfumes – Importados

**Site e catálogo de luxo para uma perfumaria de importados, com painel administrativo próprio.**

*O aroma perfeito para cada momento.*

![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![Django](https://img.shields.io/badge/Django-5.2-092E20?logo=django&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-produção-4169E1?logo=postgresql&logoColor=white)
![Pillow](https://img.shields.io/badge/Pillow-imagens-C9A24A)
![Mobile first](https://img.shields.io/badge/mobile-first-C9A24A)
![Testes](https://img.shields.io/badge/testes-passando-2ea44f)

</div>

<p align="center">
  <img src="docs/screenshots/desktop-inicio.jpg" alt="Página inicial" width="100%">
</p>

## Sobre o projeto

Projeto desenvolvido para a **Select Perfumes**, uma loja de perfumes importados em São José da Laje (AL).
A loja precisava de uma vitrine online à altura das marcas que vende, que funcionasse bem no celular,
onde está a maioria dos clientes, e que o próprio dono conseguisse atualizar sem depender de ninguém.

A direção visual segue o padrão das grandes maisons (Chanel, Gucci, Louis Vuitton): fundo escuro,
dourado metálico com gradiente, tipografia serifada, muito respiro e animações discretas.
A venda acontece pelo WhatsApp, que já abre com a mensagem pronta do produto escolhido.

## Telas

| Catálogo com filtros | Página do produto |
|---|---|
| ![Catálogo](docs/screenshots/desktop-catalogo.jpg) | ![Produto](docs/screenshots/desktop-produto.jpg) |

![Lançamentos](docs/screenshots/desktop-lancamentos.jpg)

### No celular (site e painel do dono)

<p align="center">
  <img src="docs/screenshots/mobile-inicio.jpg" alt="Início no celular" width="24%">
  <img src="docs/screenshots/mobile-catalogo.jpg" alt="Catálogo no celular" width="24%">
  <img src="docs/screenshots/mobile-painel.jpg" alt="Painel – lista de perfumes" width="24%">
  <img src="docs/screenshots/mobile-painel-edicao.jpg" alt="Painel – edição de perfume" width="24%">
</p>

## Funcionalidades

**Site público**
- Página inicial com banners rotativos, seções **Lançamentos** e **Mais vendidos** e botão flutuante do WhatsApp
- Catálogo com busca, filtros por categoria, marca e faixa de preço, ordenação e paginação
- Seção **Promoções** (página própria e vitrine na página inicial) com desconto, economia em R$ e prazo da oferta. O link aparece no menu só quando há promoção ativa
- Página do produto com galeria, pirâmide olfativa (topo, coração e fundo), selo **Esgotado** e preço promocional com desconto
- Botão **Comprar pelo WhatsApp** com mensagem pronta: *"Olá! Tenho interesse no perfume [NOME] – [VOLUME]ml. Ainda está disponível?"*
- Páginas **Sobre** e **Contato** (mapa, horário e redes sociais)
- Fotos dos produtos sempre inteiras, com o fundo original, dentro de uma moldura dourada

**Painel administrativo (só o dono)**
- Login próprio em **URL secreta** configurável (o `/admin` do Django nem está instalado)
- Cadastro de perfumes com **várias fotos** e escolha da foto principal
- **Promoções em dois toques:** desconto rápido (5% a 30%) ou preço livre, com cálculo automático, prévia de como fica no site e **data de término** (a promoção acaba sozinha)
- **Um toque** para marcar Disponível/Esgotado, Lançamento ou Mais vendido, sem recarregar a página
- Gestão de categorias, marcas, banners da página inicial e dados da loja
- Interface pensada para o celular

## Destaques técnicos

- **Arquitetura em apps Django:** `core` (site e configurações), `catalog` (produtos) e `dashboard` (painel)
- **Otimização automática de imagens com Pillow:** corrige a rotação do celular, redimensiona, comprime, remove metadados EXIF e gera miniaturas. PNG com transparência vira WebP.
- **Segurança:**
  - CSRF em todos os formulários e senhas com hash PBKDF2
  - Limite de tentativas de login por IP, gravado no banco
  - Usuários que não são da equipe recebem 404 no painel
  - Cabeçalhos `noindex` e `no-store` nas páginas do painel
  - Em produção: HTTPS, HSTS e cookies seguros
  - Segredos no `.env`
- **SEO:** títulos e descrições por página, Open Graph (prévia no WhatsApp e Instagram), dados estruturados `schema.org/Product`, `sitemap.xml` e `robots.txt`
- **Front-end sem frameworks:** HTML semântico, CSS mobile first com variáveis e JavaScript puro (IntersectionObserver, fetch e gestos de toque), com suporte a `prefers-reduced-motion`
- **Banco:** SQLite no desenvolvimento e PostgreSQL em produção, via `DATABASE_URL`
- **Deploy pronto** para Render (`render.yaml`) e Railway (`railway.json`), com gunicorn e WhiteNoise. Armazenamento opcional em S3 ou Cloudflare R2.
- **Versão estática para o Netlify:** o comando `export_static` gera o site público em HTML, e os filtros do catálogo rodam no navegador (`netlify.toml`)
- **Testes automatizados** das páginas públicas, filtros, mensagem do WhatsApp, permissões do painel e bloqueio de login

## Como rodar

```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
python manage.py migrate
python manage.py seed_demo          # 6 perfumes de demonstração
python manage.py createsuperuser    # login do painel
python manage.py runserver
```

Site em http://127.0.0.1:8000 e painel em http://127.0.0.1:8000/painel-select/.
Testes: `python manage.py test`.

O guia completo (estrutura de pastas, publicação no Render ou no Railway e manual do dono) está em
[**docs/GUIA.md**](docs/GUIA.md).

## Stack

Python 3.12 · Django 5.2 · Pillow · PostgreSQL / SQLite · gunicorn · WhiteNoise ·
HTML5 · CSS3 · JavaScript

---

<sub>As fotos dos perfumes de demonstração são ilustrações geradas para o projeto. Marcas citadas pertencem aos seus respectivos donos.</sub>
