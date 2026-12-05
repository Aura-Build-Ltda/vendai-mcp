# Assets — PLG2-01 (rascunho)

> **Status: LOGO TROCADO pelo Yuri em 2026-12-04 ~13:13 -03** —
> `icon-maskable-512.png` (símbolo "V" branco em fundo forest, ponto
> vermelho, enviado por ele). Nada aqui foi publicado, submetido ou
> copiado para nenhum repo. O wordmark anterior
> (`vendai-avatar-01-forest-horizontal-1080.png`, logo por decisão de
> ~12:57 -03) fica em `assets/` como **imagem de destaque (banner)**,
> sem referência de logo nos JSONs. A marca circular oficial (DESIGN.md
> v2.0.0, §6, e arquivos de `web/public/brand/` do vend-ai) fica só
> como **alternativa registrada** — os manifestos não a referenciam.
> A variante escura quadrada (`logo-dark.*`), derivada por troca de
> cores da arte oficial conforme a tabela §6.2 — sem redesenho —
> também fica como alternativa.
>
> Verificado em **2026-12-04**. Origem: `Aura-Build-Ltda/vend-ai`, branch
> `main` (commit `0840e821`), `web/public/brand/` e `site/src/app/icon.svg`.
> O arquivo do logo foi enviado pelo Yuri em 2026-12-04 e salvo com o
> nome original em `assets/`.

## Origem oficial (DESIGN.md §6)

- **Superfície clara:** marca circular `vendai-circle-alter.svg` — disco
  forest `#0B2017`, "V" branco, ponto vermelho `#F04A3A` (2048×2048,
  quadrado). É também o `site/src/app/icon.svg` (arquivo idêntico, mesmo
  SHA) e o favicon/ícone do site.
- **Superfície escura:** `vendai-circle-white.svg` / `vendai-mark-white.svg`
  — disco lima `#B8F08A`, "V" forest `#0B2017`, ponto `#F04A3A` (arquivos
  idênticos entre si; viewBox `0 0 2048 2277`, **não quadrado** — por isso
  a variante escura quadrada abaixo foi derivada da geometria do
  `vendai-circle-alter.svg`, com as cores da linha "Escura" da tabela §6.2).
- **Wordmark** (`vendai-wordmark-forest.svg` / `-lime.svg`) **não** é usada
  aqui: é horizontal (7458×1586), ilegível em 48 px; os manifestos exigem
  ícone quadrado.
- Regra §6.3: não redesenhar, recortar, esticar nem recolorir fora das
  tabelas. Nada aqui faz isso: `logo.svg` é cópia literal do arquivo
  oficial; `logo-dark.svg` é só a troca de cores prevista na tabela §6.2.

## Arquivos entregues

| Arquivo | Formato / tamanho | Origem | Referenciado por |
|---|---|---|---|
| `icon-maskable-512.png` | **PNG RGB, 512×512, 14.474 bytes** (fundo forest opaco, sem transparência) | **Arquivo enviado pelo Yuri em 2026-12-04 ~13:13 -03** — símbolo "V" branco em fundo forest `#0B2017`, ponto vermelho; nome original preservado | `plugin.json` → `interface.logo`, `composerIcon`, `logoDark`, `composerIconDark`; `claude-plugin.json` → `icon` — **o mesmo arquivo nas 4 posições** (o fundo forest já é escuro, por isso não há variante escura separada). **Por que lê melhor em 48 px que o wordmark:** o símbolo ocupa o quadro inteiro, sem texto pequeno — coerente com o brandbook, que manda usar o símbolo em tamanhos ≤ 40 px. |
| `vendai-avatar-01-forest-horizontal-1080.png` | **PNG RGBA, 1080×1080, 28.164 bytes** | **Arquivo enviado pelo Yuri em 2026-12-04** — wordmark Vend.AI em fundo forest; nome original preservado | **Imagem de destaque (banner)** — foi o logo por decisão de ~12:57 -03 e foi substituída em ~13:13 -03; **sem nenhuma referência de logo nos JSONs** desde então. |
| `logo.svg` | SVG, 2048×2048, 671 bytes | Cópia literal de `web/public/brand/vendai-circle-alter.svg` (SHA `912be242f9a4`) | — (alternativa registrada; fonte dos PNGs do círculo; reserva vetorial) |
| `logo.png` | PNG RGBA, 512×512, 20.626 bytes | Render de `logo.svg` (cairosvg 2.9.1, a partir do SVG oficial) | — (alternativa registrada; **não** referenciado pelos manifestos desde 2026-12-04 ~12:57 -03) |
| `composer-icon.svg` | SVG, 2048×2048, 671 bytes | Mesmo desenho de `logo.svg` (a marca do compositor é a mesma) | — (alternativa registrada; reserva vetorial) |
| `composer-icon.png` | PNG RGBA, 512×512, 20.626 bytes | Render de `composer-icon.svg` | — (alternativa registrada; **não** referenciado pelos manifestos desde 2026-12-04 ~12:57 -03) |
| `logo-dark.svg` | SVG, 2048×2048, 673 bytes | `logo.svg` com troca de cores §6.2 escura: disco `#B8F08A`, "V" `#0B2017`, ponto `#F04A3A` | — (alternativa registrada; fonte dos PNGs escuros; reserva vetorial) |
| `logo-dark.png` | PNG RGBA, 512×512, 20.729 bytes | Render de `logo-dark.svg` | — (alternativa registrada; **não** referenciado pelos manifestos desde 2026-12-04 ~12:57 -03) |
| `composer-icon-dark.svg` | SVG, 2048×2048, 673 bytes | Mesmo desenho de `logo-dark.svg` | — (alternativa registrada; reserva vetorial) |
| `composer-icon-dark.png` | PNG RGBA, 512×512, 20.729 bytes | Render de `composer-icon-dark.svg` | — (alternativa registrada; **não** referenciado pelos manifestos desde 2026-12-04 ~12:57 -03) |
| `vendai-circle-alter.svg` | SVG, 671 bytes | Cópia literal do arquivo oficial (referência) | — |
| `vendai-circle-white.svg` | SVG, 681 bytes | Cópia literal do arquivo oficial (referência) | — |
| `vendai-mark-white.svg` | SVG, 681 bytes | Cópia literal do arquivo oficial (referência, idêntico ao anterior) | — |
| `icon.svg` | SVG, 671 bytes | Cópia literal de `site/src/app/icon.svg` (idêntico ao alter) | — |

O logo atual (`icon-maskable-512.png`) e os PNGs do círculo têm
512×512 px (mínimo OpenAI: 48×48) e < 5 MiB. O wordmark
(`vendai-avatar-01-forest-horizontal-1080.png`, imagem de destaque)
tem 1080×1080. Verificação visual em 2026-12-04: "V" branco sobre
fundo forest + ponto vermelho (logo atual); "V" branco sobre disco
forest + ponto vermelho (claro); "V" forest sobre disco lima + ponto
vermelho (escuro) — legíveis.

## Cores de marca (contraste WCAG, calculado em 2026-12-04)

| Campo | Valor | Contraste | Exigência |
|---|---|---|---|
| `brandColor` | `#0B2017` (forest-900) | **17,03:1** vs branco `#FFFFFF` | ≥ 2:1 — OK |
| `brandColorDark` | `#B8F08A` (lime-300) | **12,17:1** vs `#212121` | ≥ 2:1 — OK |

Atenção: lima `#B8F08A` sobre branco tem só 1,32:1 — por isso ela só é
usada como `brandColorDark` (fundo escuro), nunca sobre claro.

## Onde os arquivos vão no PR

- **Claude/Codex** (`plugins/vendai/` no repo vendai-mcp): `assets/` dentro
  do plugin, e `icon` como `./assets/icon-maskable-512.png`.
- **OpenAI (ZIP de submissão):** `assets/` na raiz do ZIP, referenciado
  como `./assets/...` no `plugin.json` (é o que os rascunhos já trazem).
