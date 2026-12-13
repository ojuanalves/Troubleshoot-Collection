# FortiOS CLI Field Guide

Guia de comandos FortiOS para troubleshooting do dia a dia. Site estático, sem dependências, pronto para GitHub Pages.

## Publicar

O site é **um único arquivo**: `Pages/docs/index.html` (CSS, JS, ícones e busca embutidos).
O workflow `.github/workflows/deploy-pages.yml` publica a pasta `Pages/docs` a cada push na `main`
(Settings → Pages → Source: **GitHub Actions**).

Para editar por fora: baixe `Pages/docs/index.html`, altere e suba o arquivo de volta no mesmo caminho.

## Estrutura

```
docs/index.html             ← publicado pelo Pages (arquivo único, gerado)
build/
  content.py                ← TODO o conteúdo
  build_single.py           Gera docs/index.html (arquivo único)
  build.py                  Gera a versão multi-página (opcional)
  assets/                   Fonte do CSS/JS
  icons/                    Ícones usados (Fortinet Icon Library, versão white)
```

Regenerar o arquivo único: `python3 Pages/build/build_single.py`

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
