# EDL — formato da Edit Decision List

A EDL é o contrato entre os Agents (que decidem) e os backends (que executam). Um arquivo JSON por
peça final. Caminhos relativos são resolvidos a partir da pasta do próprio JSON.

A mesma EDL roda em todos os backends:

| Backend | Comando | Resultado |
|---|---|---|
| **Claude (ffmpeg)** | `oslo_video.py render edl.json [--preview]` | MP4 final + `.ass` + `.srt` |
| **CapCut** | `oslo_video.py capcut edl.json [--name X]` | Projeto nativo na pasta de rascunhos do CapCut |
| **Kapwing / Descript** | `render` com `burn:false` → upload via MCP oficial | Projeto editável online + MP4 exportado |

```json
{
  "source": "../input/bruto.mp4",
  "output": "out/reel-01.mp4",
  "lens": "reels",
  "width": 1080, "height": 1920, "fps": 30,
  "reframe": "fill",
  "segments": [
    {"start": 12.40, "end": 15.10, "zoom": 1.0, "focus_x": 0.5, "focus_y": 0.4},
    {"start": 15.62, "end": 21.00, "zoom": 1.15}
  ],
  "captions": {
    "transcript": "transcript.revisado.json",
    "burn": true,
    "style": {"font": "Montserrat", "size": 84, "color": "#FFFFFF", "highlight": "#FFD400",
              "outline": 6, "outline_color": "#000000", "bold": true, "uppercase": true,
              "position": "bottom", "margin_v": 560, "words_per_line": 3}
  },
  "overlays": [{"text": "O ERRO QUE CUSTA CARO", "start": 0.0, "end": 2.5}],
  "overlay_style": {"size": 96, "box": "#111111", "position": "top", "margin_v": 260},
  "fonts_dir": "~/OSLO-Video/brands/minha-brand/assets/fonts",
  "music": {"file": "~/OSLO-Video/brands/minha-brand/assets/musicas/bg.mp3", "volume": 0.12, "duck": true},
  "lufs": -14
}
```

## Campos

| Campo | Obrigatório | Descrição |
|---|---|---|
| `source` | sim | Vídeo bruto. |
| `output` | sim | MP4 de saída (no CapCut, vira o nome do projeto). |
| `lens` | sim | `reels` (1080×1920) ou `long` (1920×1080). |
| `width`/`height`/`fps` | não | Sobrescrevem o padrão da lente. |
| `reframe` | não | `fill` (corta e preenche — padrão reels), `fit` (barras — padrão long), `blur` (fundo desfocado). |
| `segments[]` | não | Trechos do bruto em ordem de montagem (segundos do bruto). Vazio = vídeo inteiro. |
| `segments[].zoom` | não | Punch-in (1.0 = sem zoom; 1.1–1.3 é o normal). |
| `segments[].focus_x/y` | não | 0–1, onde fica o assunto no quadro (reenquadramento e zoom miram aqui). |
| `captions.transcript` | não | Transcrição **revisada** (`{"words":[{"w","s","e"}]}`), tempos do bruto. O engine remapeia para a timeline editada. |
| `captions.burn` | não | `false` = não queima; só gera `.srt` (útil no YouTube). |
| `captions.style` | não | Sobrescreve o estilo padrão da lente. `highlight` = cor da palavra ativa (só no backend Claude; no CapCut use o template de legenda). `capcut_size` força o tamanho no CapCut. |
| `overlays[]` | não | Textos na tela (hook, títulos, CTA), tempos **da timeline editada**. |
| `overlay_style` | não | Estilo dos overlays; `box` = cor da caixa atrás do texto. |
| `fonts_dir` | não | Pasta com as fontes da brand (backend Claude). No CapCut a fonte precisa estar instalada no sistema. |
| `music` | não | Trilha em loop; `duck` abaixa a música quando há voz (backend Claude). |
| `lufs` | não | Loudness alvo (padrão −14, YouTube/Instagram). Só backend Claude. |

## Diferenças entre backends

| Recurso | Claude (ffmpeg) | CapCut |
|---|---|---|
| Cortes, ordem, zoom, foco | ✅ | ✅ (foco aproximado — conferir) |
| Reframe fill/fit/blur | ✅ | ✅ |
| Legenda com palavra destacada | ✅ | Texto editável; destaque via template de legenda do CapCut |
| Overlays com caixa | ✅ | ✅ |
| Música em loop | ✅ com ducking | ✅ sem ducking (ajustar no CapCut) |
| Loudness −14 LUFS | ✅ | Ajustar no export do CapCut |
| Exportar MP4 | automático | Manual no CapCut, ou Claude via computer-use |
