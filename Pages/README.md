# FortiOS CLI Field Guide

Guia de comandos FortiOS para troubleshooting do dia a dia. Site estático, sem dependências, pronto para GitHub Pages.

## Publicar

```bash
cd fortios-cli-guide
git remote add origin https://github.com/<usuario>/<repo>.git
git push -u origin main
```

O pacote já vem com o repositório Git criado e o primeiro commit feito.

No GitHub: **Settings → Pages → Build and deployment → Deploy from a branch → `main` / `/docs` → Save**.

O site fica em `https://<usuario>.github.io/<repo>/`. Também abre direto do disco (`docs/index.html`).

> Repositório privado precisa de plano pago do GitHub para usar Pages. No plano free, o repositório tem que ser público.

## Estrutura

```
docs/                       ← publicado pelo Pages (gerado, não editar à mão)
  index.html                Visão geral, régua de impacto, cards por categoria
  cli/<categoria>.html      Uma página por categoria (23)
  404.html  .nojekyll
  assets/                   CSS, JS, índice de busca e ícones
build/
  content.py                ← TODO o conteúdo
  build.py                  Gera docs/ a partir de content.py
  assets/                   Fonte do CSS/JS
  icons/                    Ícones usados (Fortinet Icon Library, versão white)
.github/workflows/
  rebuild-docs.yml          Regera docs/ sozinho quando build/ muda
```

## Editar conteúdo

Tudo fica em `build/content.py`. Estrutura de uma categoria:

```python
{
 "slug": "vpn", "title": "VPN", "group": "Security", "icon": "IPsec-VPN",
 "lead": "Frase curta do topo da página.",
 "sections": [
  S(None, ...),              # comandos que servem a todas as subcategorias
  S("IPsec", ...),           # subcategoria
  S("IPsec dial-up", ...),
  S("SSL-VPN", ...),
 ]},
```

Cada comando:

```python
I("Nome",
  "Descrição curta.",
  "diagnose sys session stat",      # multilinha com """ """
  ["`exemplo` com texto"],          # texto e/ou ("code", "bloco")
  lv=0,                             # 0 None · 1 Low · 2 Medium · 3 High · 4 Outage
  note="Texto da nota",             # opcional
  kind="warning")                   # note | important | warning | caution
```

- Categoria com **2 ou mais** subcategorias ganha a árvore na barra lateral e os atalhos no topo da página.
- `S(None, ...)` aparece primeiro, com o rótulo "Applies to every subcategory".
- Cada categoria precisa de um ícone diferente (nome do arquivo em `build/icons/` sem `-white.svg`); o build falha se repetir.

Depois de editar:

- **Pelo GitHub (web):** salve o `content.py`. A Action `Rebuild docs` regenera `docs/` e faz o commit.
- **Local:** `python3 build/build.py` e faça commit de `build/` e `docs/`.

## Atalhos

- `/` ou `Ctrl/⌘ + K` → busca (barra lateral)
- `↑ ↓ Enter` → navegar nos resultados
- Clique em qualquer `código inline` copia o trecho
- **Stop debug** (topo) copia `diagnose debug disable` + `diagnose debug reset`
