# OSLO. Video — Sistema de Edição de Vídeo

Ferramenta proprietária da OSLO. Um sistema de edição de vídeo que roda dentro do **Claude Code**
(terminal ou app desktop) a partir de pedidos em linguagem natural, com cinco Agents, duas lentes
de edição, várias brands, cada uma com seu **Código de Edição**, e quatro formas de executar a edição.

> **Manual de uso:** [`docs/OSLO-Video-Manual.pdf`](docs/OSLO-Video-Manual.pdf) (instalação, comandos e as três formas de editar)
>
> Spec completa: [`docs/OSLO-Video-Spec.pdf`](docs/OSLO-Video-Spec.pdf) · [`.docx`](docs/OSLO-Video-Spec.docx) · [`.md`](docs/SPEC.md)

## O que tem dentro

| Peça | Onde | Papel |
|---|---|---|
| Agent Orquestrador | `skills/oslo-video/SKILL.md` | Conversa com você, cadastra brands, delega e aplica os portões de qualidade |
| Agent Editor de Vídeo | `agents/oslo-editor-video.md` | Pedido + Código → EDL → render |
| Agent Revisor da Edição | `agents/oslo-revisor-edicao.md` | Audita o vídeo contra o Código |
| Agent Revisor de Legenda e Ortografia | `agents/oslo-revisor-legenda.md` | Corrige transcrição e confere legendas |
| Agent de Cortes | `agents/oslo-cortes.md` | Vídeo longo → melhores momentos para shorts |
| Engine | `skills/oslo-video/engine/` | Executa: ffmpeg, transcrição, CapCut |
| Código de Edição (template) | `skills/oslo-video/templates/codigo-de-edicao.md` | A "bíblia" de cada brand |
| MCP Kapwing + Descript | `.mcp.json` | Editores online com integração oficial |

**Lentes:** `reels` (9:16, short content) e `long` (16:9, YouTube).
**Backends:** `claude` (MP4 pronto, local) · `kapwing` (editor online, MCP oficial) ·
`capcut` (projeto nativo no app CapCut) · `descript` (edição por texto, MCP oficial).

## Instalação (qualquer computador)

1. **Claude Code** instalado (`npm i -g @anthropic-ai/claude-code` ou app desktop).
2. **ffmpeg com libass** (necessário para legendas queimadas):
   - macOS: `brew install ffmpeg-full` (o `ffmpeg` padrão do Homebrew vem sem libass; o engine acha o `ffmpeg-full` sozinho)
   - Windows: `winget install Gyan.FFmpeg` (build "full")
   - Linux: `sudo apt install ffmpeg`
3. **Python 3.9+** e, para transcrição: `pip install faster-whisper`
4. Opcional, backend CapCut: `pip install pycapcut==0.0.4`
5. No Claude Code:
   ```
   /plugin marketplace add OSLOAISTUDIO/oslo-video-editor
   /plugin install oslo-video@oslo
   ```
6. Opcional, Kapwing/Descript: `/mcp` → `kapwing` (ou `descript`) → **Authenticate** com a conta da OSLO.
7. **Setup da empresa:** `/oslo-video:setup [NOMEEMPRESA]` — passo a passo guiado: dependências, pasta
   das brands, backup no Google Drive (padrão), modelos, login de Kapwing/Descript em `/mcp` e teste
   das trilhas. Termina com uma checklist de pendências. Nenhuma chave de API: o Openverse é anônimo.
8. Teste: peça "checa a instalação do oslo video" — o Orquestrador roda `oslo_video.py check`.

Onde ficam os dados: `[pasta do setup]/brands/[BRAND]/` (sugestão `~/[NOMEEMPRESA]-Video`). Pode ser
local, Google Drive, Dropbox, OneDrive ou servidor; `OSLO_VIDEO_HOME` tem prioridade sobre o setup.
Passo a passo de cada local: seção 2.8 do manual.

**Modelos:** Orquestrador e Editor em Opus 5.5 (Editor esforço médio) · Revisor da Edição e Cortes em
Sonnet 5.5 (médio) · Revisor de Legenda em Haiku 5.5. Troque por Agent com
`/oslo-video:modelo <agent|todos> <opus|sonnet|haiku|fable> [esforço]`.

## Uso

```
/oslo-video:nova-brand Clínica Aurora
/oslo-video:editar clinica-aurora reels ~/Downloads/bruto.mp4 "reel sobre o mito do clareamento"
/oslo-video:cortes clinica-aurora ~/Downloads/podcast-ep12.mp4 6
/oslo-video:trilhas clinica-aurora buscar "lofi"
/oslo-video:modelo cortes opus
/oslo-video:brands
```

Ou só peça: *"edita esse vídeo pra Aurora no formato reels e manda pro Kapwing"*.

## Engine (CLI)

```
python3 skills/oslo-video/engine/oslo_video.py check | brands | init-brand <nome>
  probe | silences | scenes | contact | frames | transcribe <video>
  render <edl.json>... [--preview]
  capcut <edl.json>... [--name X] [--drafts DIR] [--dry-run]
  setup [--empresa X] [--home DIR] [--backup DIR]
  config [model|effort <valor> --agent editor|revisor-edicao|revisor-legenda|cortes|todos] · backup [--brand X]
  music search "<termo>" | add <brand> <id|url|arquivo> | list | group | pick | approve
```

Formato da EDL: [`skills/oslo-video/reference/edl.md`](skills/oslo-video/reference/edl.md).
Testes: `cd skills/oslo-video/engine && python3 test_engine.py`.

## Limites conhecidos

- **CapCut** não tem API pública. O backend escreve rascunhos via `pycapcut` (não oficial; validado
  pelo autor no CapCut para Windows). Os termos do CapCut restringem automação — uso por decisão da OSLO.
- **Kapwing/Descript** usam créditos do plano da conta conectada; os nomes das ferramentas vêm do
  servidor MCP de cada um.
- **Trilhas:** busca automática via Openverse (CC0/CC BY). A YouTube Audio Library não tem API
  pública: baixe no YouTube Studio e registre com `music add`.
- Destaque palavra-a-palavra nas legendas e ducking de música: automáticos no backend `claude`;
  nos editores externos, via template/ajuste do próprio editor.
