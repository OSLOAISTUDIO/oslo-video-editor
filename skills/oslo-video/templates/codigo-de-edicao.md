---
brand: {{BRAND}}
slug: {{SLUG}}
versao: 0.1
status: rascunho        # rascunho | aprovado  — Agents só editam com "aprovado"
atualizado: {{DATA}}
backend_padrao: claude  # claude | kapwing | capcut | descript (pode combinar: claude+kapwing)
---

# Código de Edição — {{BRAND}}

> A bíblia de edição desta brand. Todo Agent lê este arquivo inteiro antes de qualquer decisão.
> Se algo não está aqui, o Agent pergunta ao Orquestrador — não inventa.

## 1. Essência
- **Em uma frase, o que os vídeos desta brand precisam fazer:**
- **3 adjetivos da edição:**
- **A edição É:** (ex.: seca, direta, sem firula)
- **A edição NUNCA É:** (ex.: meme, transição chamativa, emoji)
- **Público e onde assiste:**

## 2. Referências analisadas
| Referência | Lente | O que extrair | O que NÃO copiar | Ritmo medido |
|---|---|---|---|---|
| | | | | cortes/min · plano médio (s) |

## 3. Lente REELS (short content, 9:16)
- **Duração alvo:** 20–45 s (máx. 60 s)
- **Hook (0–3 s):** tipo de abertura (pergunta, afirmação forte, resultado primeiro); texto na tela sim/não
- **Ritmo:** plano médio de __ s; cortar silêncios > __ s; respirações cortadas sim/não
- **Zoom/punch-in:** a cada __ cortes, entre 1.1 e 1.25; nunca em __
- **Reframe:** fill | blur; onde o rosto fica (focus_y ~0.35)
- **Legendas:** fonte __, tamanho __, cor __, destaque __, palavras por linha __, CAIXA ALTA sim/não, posição __
- **Safe zones:** nada importante nos 250 px de baixo nem nos 200 px de cima (UI do app)
- **Textos na tela:** quando usar, estilo, máximo de palavras
- **Música/SFX:** gênero, volume (−20 a −25 dB sob a voz), SFX sim/não
- **CTA final:** texto e duração
- **Proibido:**

## 4. Lente LONG (YouTube, 16:9)
- **Duração alvo:**
- **Estrutura:** cold open (0–30 s) → vinheta? → capítulos → CTA → end screen (últimos 20 s livres)
- **Ritmo:** mais respiro que reels; cortar só silêncios > __ s e erros
- **B-roll / inserts:** quando e de onde
- **Lower thirds:** estilo, quando aparece o nome do convidado
- **Legendas:** queimadas sim/não (padrão: não, sobe `.srt` no YouTube)
- **Música:** só intro/transições | fundo contínuo
- **Loudness:** −14 LUFS
- **Capítulos:** gerar timestamps no relatório sim/não
- **Proibido:**

## 5. Legendas & ortografia
- **Idioma / variante:** pt-BR
- **Glossário (como escrever SEMPRE):**
  | Termo falado | Grafia correta |
  |---|---|
  | | |
- **Nomes próprios e marcas:**
- **Palavrões / termos sensíveis:** manter | censurar (***) | cortar
- **Números:** por extenso até dez | sempre algarismos
- **Pontuação na legenda:** sem ponto final | normal
- **Vícios de fala a limpar na legenda:** "né", "tipo", "é..." (sim/não)

## 6. Cortes (long → shorts)
- **O que é "um bom momento" para esta brand:** (ex.: opinião forte, número surpreendente, história com virada)
- **Temas prioritários:**
- **Temas proibidos / sensíveis:**
- **Duração de cada corte:** 20–60 s
- **Quantos cortes por vídeo longo:**
- **O corte precisa fazer sentido sozinho (sem contexto)?** sim
- **Hook escrito por corte:** sim/não

## 7. Editores externos (CapCut · Kapwing · Descript)
- **Kapwing — brand kit / template de legenda / workspace:**
- **Descript — template de composição / Drive:**
- **CapCut — template de legenda (nome no CapCut):**
- **Fonte instalada no sistema:**
- **Transições/efeitos permitidos (nomes no CapCut):**
- **Preset de exportação:** 1080p · 30 fps · alta qualidade
- **Pasta de rascunhos:** (padrão do CapCut, ou caminho)

## 8. Assets
- Logo: `assets/logos/`
- Fontes: `assets/fonts/`
- Músicas: `assets/musicas/` (biblioteca e grupos na seção 11)
- LUT / cor:

## 9. Parâmetros técnicos (lidos pelo Agent Editor para montar a EDL)
```yaml
reels:
  reframe: fill
  captions: {font: Arial, size: 84, color: "#FFFFFF", highlight: "#FFD400", outline: 6,
             outline_color: "#000000", bold: true, uppercase: true, position: bottom,
             margin_v: 560, words_per_line: 3}
  overlay_style: {size: 96, box: "#000000", position: top, margin_v: 260}
  silence_cut_s: 0.35
  zoom: [1.1, 1.2]
  music_volume: 0.10
long:
  reframe: fit
  captions: {burn: false, words_per_line: 8}
  silence_cut_s: 0.8
  zoom: [1.0, 1.1]
  music_volume: 0.06
lufs: -14
fonts_dir: assets/fonts
trilha: {grupo_reels: null, grupo_long: null, duck: true}  # grupos da seção 11
```

## 10. Aprendizados (changelog)
> O Orquestrador adiciona aqui toda decisão aprovada/reprovada pelo cliente. Isso vira regra.

| Data | Projeto | Aprendizado | Virou regra em |
|---|---|---|---|
| {{DATA}} | — | Código criado | — |

## 11. Trilha sonora
> Biblioteca da brand: `assets/musicas/biblioteca.json` (gerida com `ENGINE music ...`).
- **Perfil sonoro (tirado das referências):** gênero, energia, BPM aproximado, com/sem vocal
- **Grupos de trilhas preferidas:**
  | Grupo | Quando usar | Lente |
  |---|---|---|
  | | | reels / long |
- **Licenças aceitas:** CC0 · CC BY (com crédito) · YouTube Audio Library · licenciadas pela brand
- **Onde vai o crédito (CC BY):** descrição do post | tela final
- **Nunca usar:** música com direitos sem licença, trilha com vocal sob fala, …

## 12. Ferramentas extras
> O que as referências pedem e os backends atuais (claude, kapwing, capcut, descript) não fazem.
> Só entra aqui depois de o usuário aprovar a instalação.

| Necessidade | Ferramenta / MCP | Instalada em | Como os Agents usam |
|---|---|---|---|
| | | | |
