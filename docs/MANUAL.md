# OSLO. Video — Manual de Uso

Sistema de Edição de Vídeo da OSLO. · Versão 1.0 · Dezembro de 2026

Repositório: github.com/OSLOAISTUDIO/oslo-video-editor

## 1. Antes de começar

O OSLO. Video é um sistema de edição de vídeo que funciona dentro do Claude Code. Você pede em português ("faz um reel desse vídeo para a Aurora") e cinco Agents trabalham em sequência: o **Orquestrador** conduz, o **Editor** monta, o **Revisor da Edição** e o **Revisor de Legenda** conferem, e o **Agent de Cortes** encontra os melhores momentos de vídeos longos.

Toda brand tem um **Código de Edição**: um documento com o estilo, o ritmo, as legendas, as proibições e os aprendizados daquela marca. Nada é editado para uma brand sem Código aprovado.

### 1.1 As duas lentes

| Lente | Formato | Para quê |
|---|---|---|
| Reels | 9:16, 20 a 60 s | Instagram Reels, TikTok, YouTube Shorts |
| Long | 16:9, minutos | YouTube, aulas, podcasts em vídeo |

### 1.2 As três formas de editar

| Forma | Onde o vídeo é feito | Você recebe | Quando usar |
|---|---|---|---|
| 1. Claude (local) | No seu computador, automaticamente | MP4 pronto + legendas .srt | Volume, rapidez, padrão rígido |
| 2. CapCut | Projeto aberto no app CapCut | Projeto editável no CapCut | Equipe que finaliza no CapCut |
| 3. Kapwing / Descript | Editor online, integração oficial | Link do projeto online + MP4 | Ajustes à mão no navegador, trabalho em equipe |

As três partem da mesma decisão de edição. Você pode pedir mais de uma ao mesmo tempo (por exemplo, MP4 pronto e projeto no Kapwing).

## 2. Instalação

### 2.1 O que precisa ter

| Item | Para quê | Obrigatório |
|---|---|---|
| Claude Code (terminal ou app desktop) | Onde o sistema roda | Sim |
| ffmpeg com libass | Cortar, montar e queimar legendas | Sim |
| Python 3.9 ou mais novo | Motor de edição | Sim |
| faster-whisper | Transcrever a fala | Sim, para vídeos com fala |
| pycapcut 0.0.4 | Criar projetos no CapCut | Só na forma 2 |
| Conta Kapwing ou Descript | Editor online | Só na forma 3 |

### 2.2 macOS

```
brew install ffmpeg-full
pip3 install faster-whisper
pip3 install pycapcut==0.0.4
```

> Use **ffmpeg-full**. O pacote "ffmpeg" padrão do Homebrew vem sem libass e não consegue queimar legendas. O sistema encontra o ffmpeg-full sozinho.

### 2.3 Windows

```
winget install Gyan.FFmpeg
pip install faster-whisper
pip install pycapcut==0.0.4
```

### 2.4 Linux

```
sudo apt install ffmpeg python3-pip
pip install faster-whisper
```

### 2.5 Instalar o plugin no Claude Code

Abra o Claude Code e digite:

```
/plugin marketplace add OSLOAISTUDIO/oslo-video-editor
/plugin install oslo-video@oslo
```

Reinicie o Claude Code se ele pedir. O plugin instala os 5 Agents, os comandos e a configuração do Kapwing e do Descript.

### 2.6 Conectar Kapwing e Descript (forma 3)

```
/mcp
```

Escolha **kapwing** e clique em **Authenticate**. O navegador abre: entre com a conta da OSLO e autorize. Repita para **descript** se for usar. Não é preciso chave de API.

### 2.7 Verificar se está tudo certo

Peça ao Claude:

```
checa a instalação do oslo video
```

Ele mostra o que está ok e o que falta. Os campos importantes: **libass: true** (legendas), **faster_whisper: true** (transcrição), **pycapcut: true** (só para CapCut), **ok: true** (pronto para a forma 1).

### 2.8 Atualizar e desinstalar

```
/plugin marketplace update oslo
/plugin uninstall oslo-video@oslo
```

Desinstalar não apaga suas brands nem seus projetos.

### 2.9 Configurações opcionais

| Variável de ambiente | Padrão | Para quê |
|---|---|---|
| OSLO_VIDEO_HOME | ~/OSLO-Video | Onde ficam brands e projetos. Aponte para uma pasta do Drive ou Dropbox para a equipe compartilhar |
| OSLO_FFMPEG_DIR | detectado | Pasta de um ffmpeg específico |
| OSLO_CAPCUT_DRAFTS | detectado | Pasta de rascunhos do CapCut, se for diferente do padrão |

## 3. Comandos

### 3.1 Comandos do Claude Code

| Comando | O que faz |
|---|---|
| /oslo-video:nova-brand <nome> | Cadastra uma brand e cria o Código de Edição dela |
| /oslo-video:editar <brand> <reels ou long> <arquivo> [pedido] | Edita um vídeo |
| /oslo-video:cortes <brand> <arquivo> [quantidade] | Transforma um vídeo longo em cortes |
| /oslo-video:brands | Lista as brands, a versão e o status de cada Código |

Para escolher a forma de editar, acrescente ao final: `--backend claude`, `--backend capcut`, `--backend kapwing` ou `--backend descript`. Sem isso, vale o backend padrão do Código da brand.

### 3.2 Exemplos de comandos

```
/oslo-video:nova-brand Clínica Aurora
/oslo-video:editar clinica-aurora reels ~/Downloads/bruto.mp4 reel sobre o mito do clareamento
/oslo-video:editar clinica-aurora long ~/Videos/aula-03.mp4 --backend descript
/oslo-video:cortes clinica-aurora ~/Videos/podcast-ep12.mp4 6
/oslo-video:brands
```

### 3.3 Pedidos em linguagem natural

Os comandos são atalhos. Você também pode pedir normalmente:

- "Edita esse vídeo pra Aurora no formato reels, com hook forte no começo." (arraste o arquivo para o chat ou cole o caminho)
- "Faz 5 cortes desse podcast pra Aurora e manda pro Kapwing."
- "Gera o projeto desse reel no CapCut."
- "A Aurora reclamou que as legendas estão grandes demais. Atualiza o Código."
- "Quais brands a gente tem cadastradas?"

## 4. Primeiro passo: cadastrar uma brand

Toda brand nova começa aqui. Leva de 15 a 30 minutos e só é feito uma vez.

### 4.1 O que preparar

- **Briefing:** o que é a brand, para quem fala e o que os vídeos precisam fazer.
- **Três a dez referências:** vídeos ou perfis que a brand admira, dizendo o que gosta em cada um. Arquivos de vídeo dão a análise mais precisa (o sistema mede o ritmo de cortes).
- **Identidade:** fontes (arquivos .ttf ou .otf), cores, logo, músicas licenciadas.
- **Glossário:** nomes próprios, marcas e termos técnicos que aparecem nos vídeos, com a grafia certa.

### 4.2 Como funciona

1. Rode /oslo-video:nova-brand com o nome da brand.
2. O Orquestrador faz as perguntas do briefing em blocos curtos. Responda como numa conversa.
3. Envie as referências. Para cada vídeo ele mede ritmo, analisa enquadramento e legendas e estuda o roteiro.
4. Coloque os assets nas pastas que ele indicar (assets/fonts, assets/musicas, assets/logos).
5. Ele escreve o **Código de Edição** e mostra um resumo.
6. Peça os ajustes que quiser. Quando aprovar, o Código vira versão 1.0 e a brand está pronta.
7. Recomendado: faça uma peça-piloto e comente o resultado. Os comentários viram regras no Código.

> O Código fica em ~/OSLO-Video/brands/<brand>/codigo-de-edicao.md. Ele pode ser aberto e editado como qualquer documento, mas o caminho mais seguro é pedir a mudança ao Claude, que atualiza a versão e registra o motivo.

## 5. Forma 1 — Editar no Claude (local)

O sistema faz tudo e entrega o MP4 pronto. Não precisa de outro programa.

### 5.1 Passo a passo

1. Peça a edição:

```
/oslo-video:editar clinica-aurora reels ~/Downloads/bruto.mp4 reel sobre o mito do clareamento
```

2. O sistema transcreve a fala e o Revisor de Legenda corrige a transcrição com o glossário da brand.
3. O Editor monta a edição e gera um preview rápido.
4. O Revisor da Edição confere tudo contra o Código. Se reprovar, o Editor corrige (até duas rodadas).
5. O Revisor de Legenda confere os textos finais nos frames do vídeo.
6. O sistema renderiza a versão final e entrega o resumo.

### 5.2 O que você recebe

| Arquivo | O que é |
|---|---|
| out/<peça>.mp4 | Vídeo final, H.264, volume padronizado em −14 LUFS |
| out/<peça>.srt | Legenda em arquivo, para subir no YouTube ou Instagram |
| out/<peça>.ass | Legenda estilizada (a mesma queimada no vídeo) |
| edl/<peça>.json | A decisão de edição, para refazer ou levar a outra forma |
| review/ | Folhas de contato e frames usados nas revisões |

### 5.3 O que a forma 1 faz automaticamente

- Corta silêncios, respirações, repetições e vícios de fala, sem quebrar frases.
- Começa pelo melhor trecho (hook) nos Reels.
- Faz zoom (punch-in) alternado para disfarçar os cortes.
- Reenquadra de 16:9 para 9:16 mirando no rosto, ou usa fundo desfocado.
- Queima legendas no estilo da brand, com a palavra falada em destaque.
- Coloca textos na tela (hook, CTA) com caixa de fundo.
- Põe música em loop e abaixa o volume dela quando alguém fala.

### 5.4 Pedir ajustes

Responda no chat com o que quer mudar: "corta os primeiros 2 segundos", "legenda um pouco menor", "troca o hook pela frase sobre o preço". O Editor ajusta e o vídeo passa de novo pelos revisores. Se o ajuste vale para todos os vídeos da brand, diga "isso vale sempre": vira regra no Código.

## 6. Forma 2 — CapCut

O sistema cria um **projeto do CapCut** já montado: cortes, enquadramento, zoom, legendas como texto editável, títulos e música na timeline. Você abre no CapCut, faz os retoques e exporta.

> O CapCut não tem integração oficial com outros programas. Esta forma escreve o projeto direto na pasta do CapCut usando uma biblioteca de código aberto (pycapcut). Funciona, mas não é oficial: uma atualização do CapCut pode quebrá-la, e os termos de uso do CapCut restringem automação. Usar é uma decisão da OSLO.

### 6.1 Requisitos

- CapCut para desktop instalado e aberto pelo menos uma vez (ele cria a pasta de rascunhos).
- pycapcut 0.0.4 instalado (seção 2).
- Fontes da brand instaladas no sistema (o CapCut não lê a pasta de fontes da brand).
- Funciona com mais confiança no CapCut para Windows. No Mac, teste com a sua versão antes de usar em produção.

### 6.2 Passo a passo

1. Peça a edição com o backend CapCut:

```
/oslo-video:editar clinica-aurora reels ~/Downloads/bruto.mp4 --backend capcut
```

2. O processo de edição e revisão é o mesmo da forma 1.
3. No final, o sistema cria o projeto com o nome **<brand>-<peça>** na pasta de rascunhos do CapCut.
4. Abra o CapCut e procure o projeto na lista. Se não aparecer, feche e abra o CapCut de novo.
5. Aplique o template de legenda da brand (o nome está na seção 7 do Código), ajuste o que quiser e exporte.
6. Recomendado: envie o vídeo exportado de volta ao Claude ("revisa esse export") para passar pelos revisores.

### 6.3 Claude operando o CapCut

Se você pedir e der permissão de controle do computador, o Claude abre o CapCut, abre o projeto, aplica o template de legenda, confere a timeline e exporta com o preset do Código. Ele pede acesso ao app antes e nunca mexe em conta, assinatura ou compras do CapCut.

```
gera o projeto no CapCut e exporta pra mim
```

### 6.4 Diferenças em relação à forma 1

| Recurso | No CapCut |
|---|---|
| Legenda com palavra em destaque | Aplique um template de legenda animada do CapCut |
| Música abaixando sob a voz | Ajuste manual (ou recurso de ducking do CapCut) |
| Volume padronizado (−14 LUFS) | Ajuste na exportação |
| Enquadramento com foco | Aproximado: confira se o rosto ficou bem posicionado |

### 6.5 Testar sem gravar nada

```
python3 <pasta da skill>/engine/oslo_video.py capcut edl/<peça>.json --dry-run
```

Mostra o plano do projeto (trechos, zoom, legendas, títulos) sem criar nada no CapCut.

## 7. Forma 3 — Kapwing e Descript (editor online)

Editores online com **integração oficial** com o Claude. O sistema monta o vídeo com precisão e o envia ao editor online, onde aplica brand kit, legendas e textos. A equipe pode continuar editando no navegador.

### 7.1 Qual escolher

| Editor | Melhor para | Pontos fortes |
|---|---|---|
| Kapwing | Reels e cortes | Parecido com o CapCut, templates, legendas animadas, brand kit, edição em equipe |
| Descript | Vídeos longos e podcasts | Edição pelo texto, remoção de vícios de fala, exporta para Premiere e DaVinci Resolve |

### 7.2 Requisitos

- Conta no Kapwing ou no Descript, conectada em /mcp (seção 2.6).
- Brand kit e template de legenda configurados no editor, com os nomes anotados na seção 7 do Código.
- O uso consome créditos ou minutos do plano da conta. O sistema pergunta antes de qualquer ação que gaste créditos, publique ou compartilhe.

### 7.3 Passo a passo

1. Peça a edição:

```
/oslo-video:editar clinica-aurora reels ~/Downloads/bruto.mp4 --backend kapwing
```

2. O sistema monta o vídeo no seu computador (cortes, zoom, enquadramento e volume exatos, sem legenda queimada).
3. Envia a montagem, a legenda revisada, a música e os assets ao editor online e cria o projeto **<brand> · <peça>**.
4. Aplica brand kit, template de legenda, hook e CTA conforme o Código.
5. Exporta, baixa o MP4 e passa pelos dois revisores.
6. Entrega o MP4 e o **link do projeto online**.

### 7.4 Ajustar à mão

Abra o link do projeto e edite normalmente no Kapwing ou no Descript. Se quiser que o sistema revise a versão ajustada, exporte e peça: "revisa esse export da Aurora".

## 8. Cortes: vídeo longo em vários shorts

1. Peça os cortes:

```
/oslo-video:cortes clinica-aurora ~/Videos/podcast-ep12.mp4 6
```

2. O sistema transcreve, revisa a transcrição e mapeia as pausas.
3. O Agent de Cortes avalia os trechos com nota de 0 a 10 em cinco critérios: Hook, Autossuficiência, Valor, Fit com a brand e Final.
4. Você recebe um ranking (cortes.md) com nota, tempos, duração, hook sugerido e o porquê de cada corte.
5. Escolha quais seguem: "faz os 4 primeiros" ou "todos com nota 7 ou mais".
6. Cada corte escolhido é polido, revisado e entregue na forma que você pedir (1, 2 ou 3).

## 9. Feedback e evolução do Código

- **Ajuste de uma peça:** peça no chat. Vale só para aquela peça.
- **Ajuste permanente:** diga "isso vale sempre para a brand". O Código sobe de versão (1.0 → 1.1) e registra o aprendizado.
- **Nova referência:** "a Aurora quer seguir esse estilo agora" + o vídeo. O sistema analisa e propõe as mudanças no Código.
- **Ver o histórico:** "mostra os aprendizados da Aurora".

## 10. Onde ficam os arquivos

| Pasta | Conteúdo |
|---|---|
| ~/OSLO-Video/brands/<brand>/codigo-de-edicao.md | Código de Edição |
| ~/OSLO-Video/brands/<brand>/briefing.md | Briefing |
| ~/OSLO-Video/brands/<brand>/referencias/ | Referências e análises |
| ~/OSLO-Video/brands/<brand>/assets/ | Fontes, músicas, logos |
| ~/OSLO-Video/brands/<brand>/projetos/<data>-<nome>/ | Cada trabalho: input, transcrições, edl, review, out |

## 11. Motor de edição (uso avançado)

O motor pode ser usado direto no terminal. O caminho é skills/oslo-video/engine/oslo_video.py dentro do plugin (o comando "checa a instalação do oslo video" mostra o caminho completo).

| Comando | O que faz |
|---|---|
| check | Verifica ffmpeg, libass, faster-whisper e pycapcut |
| brands | Lista brands |
| init-brand "<nome>" | Cria a estrutura de uma brand |
| probe <vídeo> | Duração, resolução, fps, áudio |
| silences <vídeo> [--db -35] [--min 0.4] | Lista as pausas |
| scenes <vídeo> [--thr 0.3] | Ritmo de cortes (cortes por minuto, plano médio) |
| contact <vídeo> -o folha.jpg [-n 20] | Folha de contato com frames |
| frames <vídeo> --at 1.5,10,42 -o pasta | Frames em tempos específicos |
| transcribe <vídeo> -o t.json [--lang pt] [--model small] | Transcrição palavra por palavra + .srt |
| render <edl.json>... [--preview] | Gera o MP4 (forma 1) |
| capcut <edl.json>... [--name X] [--drafts pasta] [--dry-run] | Gera o projeto no CapCut (forma 2) |

Exemplos:

```
python3 oslo_video.py check
python3 oslo_video.py scenes referencia.mp4
python3 oslo_video.py transcribe bruto.mp4 -o transcript.json --lang pt
python3 oslo_video.py render edl/reel-01.json --preview
python3 oslo_video.py capcut edl/reel-01.json --name aurora-reel-01
```

O formato da decisão de edição (EDL) está em skills/oslo-video/reference/edl.md.

## 12. Solução de problemas

| Problema | Solução |
|---|---|
| "libass: false" na verificação | No Mac: brew install ffmpeg-full. No Windows: instale o build "full" do ffmpeg |
| "transcrição precisa de faster-whisper" | pip install faster-whisper |
| "backend CapCut precisa de pycapcut" | pip install pycapcut==0.0.4 (não use versões 0.1 ou mais novas) |
| "pasta de rascunhos do CapCut não encontrada" | Abra o CapCut uma vez, ou defina OSLO_CAPCUT_DRAFTS com o caminho em CapCut > Configurações > Local dos rascunhos |
| Projeto não aparece no CapCut | Feche e abra o CapCut. Confira se o nome do projeto é o informado na entrega |
| Fonte errada no CapCut | Instale a fonte da brand no sistema |
| Kapwing ou Descript pedem login de novo | /mcp → escolha o servidor → Authenticate |
| Vídeo de celular aparece deitado | O sistema corrige a rotação sozinho; se persistir, envie o arquivo original (não um print ou cópia de WhatsApp) |
| Nome próprio errado na legenda | Peça para incluir no glossário da brand: não se repete |
| "brand já existe" | Use outro nome ou edite a brand existente |
| O Claude diz que o Código não está aprovado | Revise e aprove o Código da brand (seção 4) |

## 13. Dicas para os melhores resultados

- **Grave com áudio limpo:** microfone perto da boca. A transcrição e as legendas dependem disso.
- **Envie o arquivo original:** sem compressão de WhatsApp ou redes sociais.
- **Deixe espaço em volta do rosto** se o vídeo for 16:9 e virar Reels: o reenquadramento corta as laterais.
- **Mantenha o glossário em dia:** nomes de pessoas, produtos e termos técnicos.
- **Dê feedback concreto:** "o hook demorou" é melhor que "não gostei". Cada feedback vira regra.
- **Comece pela forma 1** para validar o estilo da brand, depois leve para o CapCut ou o Kapwing se a equipe quiser finalizar à mão.
