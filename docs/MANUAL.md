# OSLO. Video — Manual de Uso

Sistema de Edição de Vídeo da OSLO. · Versão 1.2 · Dezembro de 2026

Repositório: github.com/OSLOAISTUDIO/oslo-video-editor

## 1. Antes de começar

O OSLO. Video é um sistema de edição de vídeo que funciona dentro do Claude Code. Você pede em português ("faz um reel desse vídeo para a Aurora") e cinco Agents trabalham em sequência: o **Orquestrador** conduz, o **Editor** monta, o **Revisor da Edição** e o **Revisor de Legenda** conferem, e o **Agent de Cortes** encontra os melhores momentos de vídeos longos.

Toda brand tem um **Código de Edição**: um documento com o estilo, o ritmo, as legendas, a trilha sonora, as proibições e os aprendizados daquela marca. Nada é editado para uma brand sem Código aprovado.

> Neste manual, **[NOMEEMPRESA]** é o nome da sua empresa e **[BRAND]** é o nome curto de uma brand (por exemplo, clinica-aurora). Troque pelos seus nomes ao copiar os exemplos.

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
| Google Drive para desktop | Backup automático na nuvem | Recomendado (padrão do setup) |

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

### 2.7 Configurar a empresa (obrigatório na primeira vez)

Depois de instalar o plugin, rode:

```
/oslo-video:setup [NOMEEMPRESA]
```

O Claude conduz um passo a passo, uma etapa por vez, e no fim mostra uma checklist com o que ficou pronto e o que ficou pendente. As respostas ficam gravadas no computador (`~/.oslo-video.json`).

| Etapa | O que o Claude pede ou faz | Cadastro, login ou chave |
|---|---|---|
| 1. Dependências | Verifica ffmpeg, faster-whisper e pycapcut e, com sua autorização, instala o que falta | Nenhum |
| 2. Empresa | Nome da empresa | Nenhum |
| 3. Pasta das brands | Onde salvar brands e vídeos (seção 2.8) | Nenhum |
| 4. Backup | Pasta no Google Drive (seção 2.9) | Login no app Google Drive para desktop, com a conta da empresa |
| 5. Modelos | Mostra os modelos de cada Agent (seção 2.10) | Nenhum |
| 6. Formas de editar | Pergunta quais vai usar: Claude, Kapwing, Descript, CapCut | Kapwing e Descript: conta no serviço e login em /mcp. CapCut: app instalado |
| 7. Trilhas | Testa a busca de músicas | Nenhum: o Openverse não tem cadastro nem chave |
| 8. Resumo | Checklist final com pendências | — |

> O Claude nunca pede senha, token ou chave de API no chat. Todo login é feito por você, na tela oficial de cada serviço. Para usar o sistema, a empresa só precisa de uma conta Claude com acesso ao Claude Code.

**Contas por serviço:**

| Serviço | Precisa de conta? | Como conectar |
|---|---|---|
| Claude Code | Sim | Plano Claude com Claude Code (login no app ou no terminal) |
| Openverse (trilhas) | Não | Nada a fazer. Limite de uso anônimo: 100 buscas por minuto e 1.000 por dia, suficiente para o dia a dia |
| Google Drive (backup) | Sim | App Google Drive para desktop, logado com a conta da empresa |
| Kapwing | Sim, se usar a forma 3 | /mcp → kapwing → Authenticate |
| Descript | Sim, se usar a forma 3 | /mcp → descript → Authenticate |
| CapCut | Conta do próprio CapCut, se usar a forma 2 | Nada a conectar: o sistema grava o projeto na pasta do CapCut |
| YouTube Audio Library | Conta Google com YouTube Studio | Download manual das faixas (seção 9) |

Se você pedir uma edição antes do setup, o Claude faz o setup primeiro. Para mudar algo depois, rode `/oslo-video:setup` de novo: ele mostra a configuração atual e pergunta o que mudar.

### 2.8 Onde salvar as brands e os vídeos

Cada empresa guarda o material onde preferir: no próprio computador, no Google Drive, no Dropbox, no OneDrive ou num servidor da rede. O sistema usa uma única pasta raiz, e tudo fica dentro dela:

```
[pasta raiz]/brands/[BRAND]/codigo-de-edicao.md
[pasta raiz]/brands/[BRAND]/assets/
[pasta raiz]/brands/[BRAND]/projetos/
```

**Jeito recomendado: pelo setup.** Responda a pergunta 2 do setup com o caminho, ou peça a qualquer momento:

```
muda a pasta do oslo video para ~/Dropbox/[NOMEEMPRESA]-Video
```

Isso grava o campo `home` em `~/.oslo-video.json`. Por baixo, o Claude roda:

```
python3 oslo_video.py setup --home "~/Dropbox/[NOMEEMPRESA]-Video"
```

**Exemplos de caminho no macOS:**

| Onde salvar | Caminho |
|---|---|
| No computador | `~/[NOMEEMPRESA]-Video` |
| Google Drive | `~/Library/CloudStorage/GoogleDrive-[EMAIL]/Meu Drive/[NOMEEMPRESA]-Video` |
| Dropbox | `~/Library/CloudStorage/Dropbox/[NOMEEMPRESA]-Video` |
| OneDrive | `~/Library/CloudStorage/OneDrive-[NOMEEMPRESA]/[NOMEEMPRESA]-Video` |
| Servidor da rede (NAS) | `/Volumes/[SERVIDOR]/[NOMEEMPRESA]-Video` |

**Exemplos de caminho no Windows:**

| Onde salvar | Caminho |
|---|---|
| No computador | `C:\Users\[USUARIO]\[NOMEEMPRESA]-Video` |
| Google Drive | `G:\Meu Drive\[NOMEEMPRESA]-Video` |
| Dropbox | `C:\Users\[USUARIO]\Dropbox\[NOMEEMPRESA]-Video` |
| OneDrive | `C:\Users\[USUARIO]\OneDrive - [NOMEEMPRESA]\[NOMEEMPRESA]-Video` |
| Servidor da rede (NAS) | `Z:\[NOMEEMPRESA]-Video` (unidade mapeada) |

> Para achar o caminho exato no Mac, arraste a pasta do Finder para o chat do Claude: ele cola o caminho. No Windows, clique na barra de endereço do Explorador e copie.

**Outros jeitos (avançado).** A variável de ambiente `OSLO_VIDEO_HOME` vale mais que o setup. Use quando quiser fixar a pasta por máquina ou por usuário:

- Só no Claude Code: no arquivo `~/.claude/settings.json`, acrescente:

```
{ "env": { "OSLO_VIDEO_HOME": "/Users/[USUARIO]/Dropbox/[NOMEEMPRESA]-Video" } }
```

- No Mac ou Linux, para o terminal todo: acrescente ao arquivo `~/.zshrc` (ou `~/.bashrc`) e abra um terminal novo:

```
export OSLO_VIDEO_HOME="$HOME/Dropbox/[NOMEEMPRESA]-Video"
```

- No Windows, no PowerShell, e depois reabra o Claude Code:

```
setx OSLO_VIDEO_HOME "C:\Users\[USUARIO]\Dropbox\[NOMEEMPRESA]-Video"
```

A ordem de prioridade é: `OSLO_VIDEO_HOME` → pasta do setup → `~/OSLO-Video`. Para conferir qual vale agora, peça "mostra a configuração do oslo video" (campo **home_efetivo**).

**Cuidados com pastas sincronizadas:**

- Vídeo bruto é pesado. Numa pasta sincronizada, todo o material sobe para a nuvem e ocupa a cota do plano.
- No Google Drive para desktop, deixe a pasta como **disponível off-line** (ou use o modo "Espelhar arquivos"). Arquivos só "na nuvem" deixam a edição lenta.
- Para a equipe toda usar as mesmas brands, cada pessoa instala o sistema e aponta o setup para a mesma pasta compartilhada. Evite duas pessoas mudando o Código da mesma brand ao mesmo tempo.
- Para trocar de pasta sem perder nada: copie a pasta antiga inteira para o novo local e só depois mude o setup.

**GitHub.** O GitHub não serve para vídeos (limite de 100 MB por arquivo). Use-o só para versionar os textos: Códigos de Edição, briefings e bibliotecas de trilhas. Crie um repositório privado dentro da pasta raiz com este `.gitignore`:

```
*.mp4
*.mov
*.mp3
*.wav
**/projetos/*/input/
**/projetos/*/out/
```

Para guardar vídeos no GitHub mesmo assim, use Git LFS (pago acima da cota gratuita). Na prática, prefira Drive ou Dropbox para os vídeos e GitHub para os textos.

### 2.9 Backup no Google Drive

O backup é o padrão do sistema. No setup, o Claude procura o Google Drive para desktop no computador e propõe a pasta `Meu Drive/[NOMEEMPRESA]-Video-backup`.

1. Instale o **Google Drive para desktop** (drive.google.com/download) e entre com a conta da empresa.
2. Rode `/oslo-video:setup` e confirme a pasta de backup sugerida (ou informe outra).
3. Pronto: ao fim de cada entrega, o sistema copia para o Drive tudo o que é novo ou mudou naquela brand.

Para fazer o backup completo na hora:

```
faz o backup do oslo video
```

O backup nunca apaga nada no Drive, só acrescenta e atualiza. Se o Drive estiver desconectado, o sistema avisa e entrega o trabalho mesmo assim. Sem Google Drive, você pode usar uma pasta do Dropbox ou do OneDrive como backup.

> Se a pasta raiz (seção 2.8) já está no Google Drive, o backup numa segunda pasta do mesmo Drive serve como cópia de segurança contra exclusões acidentais. Para economizar espaço, aponte o backup para outra conta ou outro serviço.

### 2.10 Modelos do Claude

Cada Agent usa o modelo que combina com o trabalho dele. Padrão de fábrica:

| Agent | Nome no comando | Modelo | Esforço |
|---|---|---|---|
| Orquestrador | — | Claude Opus 5.5 | o da sessão |
| Editor de Vídeo | editor | Claude Opus 5.5 | médio |
| Revisor da Edição | revisor-edicao | Claude Sonnet 5.5 | médio |
| Revisor de Legenda e Ortografia | revisor-legenda | Claude Haiku 5.5 | padrão do modelo |
| Cortes | cortes | Claude Sonnet 5.5 | médio |

Para ver os modelos atuais:

```
/oslo-video:modelo
```

Para trocar, diga o Agent, o modelo (opus, sonnet, haiku ou fable) e, se quiser, o esforço (low, medium, high ou padrao):

```
/oslo-video:modelo cortes opus
/oslo-video:modelo revisor-legenda sonnet
/oslo-video:modelo editor opus high
/oslo-video:modelo todos sonnet
```

| Modelo | Quando usar |
|---|---|
| opus | Melhor julgamento: decisões de edição |
| sonnet | Rápido e preciso: revisões e cortes em volume |
| haiku | O mais rápido e barato: tarefas de texto bem definidas, como corrigir legenda |
| fable | Claude Fable 5.2, alternativa; compare numa peça-piloto antes de adotar |

A troca fica gravada no computador e vale para as próximas edições. `todos` aplica o mesmo modelo aos quatro Agents.

> **Orquestrador:** ele conversa com você na janela principal. Os comandos /oslo-video:* e o pedido de edição já rodam em Opus 5.5. Para a conversa inteira ficar em Opus, selecione **Opus** no seletor de modelo do app ou digite `/model opus`. Se a sessão estiver em outro modelo, o Orquestrador avisa uma vez.

### 2.11 Verificar se está tudo certo

Peça ao Claude:

```
checa a instalação do oslo video
```

Ele mostra o que está ok e o que falta. Os campos importantes: **libass: true** (legendas), **faster_whisper: true** (transcrição), **pycapcut: true** (só para CapCut), **setup_feito: true** (empresa e backup configurados), **ok: true** (pronto para a forma 1).

### 2.12 Atualizar e desinstalar

```
/plugin marketplace update oslo
/plugin uninstall oslo-video@oslo
```

Desinstalar não apaga suas brands, seus projetos, o backup nem a configuração.

### 2.13 Outras configurações

| Variável de ambiente | Padrão | Para quê |
|---|---|---|
| OSLO_VIDEO_HOME | pasta do setup | Pasta raiz das brands (seção 2.8) |
| OSLO_VIDEO_CONFIG | ~/.oslo-video.json | Arquivo de configuração da empresa |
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
| /oslo-video:trilhas <brand> [buscar, listar, preferidas] | Busca músicas livres de direitos e monta os grupos de trilhas preferidas |
| /oslo-video:setup [empresa] | Configura empresa, pasta das brands, backup no Google Drive e modelo |
| /oslo-video:modelo [agent ou todos] [opus, sonnet, haiku ou fable] [esforço] | Mostra ou troca o modelo de cada Agent |

Para escolher a forma de editar, acrescente ao final: `--backend claude`, `--backend capcut`, `--backend kapwing` ou `--backend descript`. Sem isso, vale o backend padrão do Código da brand.

### 3.2 Exemplos de comandos

```
/oslo-video:nova-brand Clínica Aurora
/oslo-video:editar clinica-aurora reels ~/Downloads/bruto.mp4 reel sobre o mito do clareamento
/oslo-video:editar clinica-aurora long ~/Videos/aula-03.mp4 --backend descript
/oslo-video:cortes clinica-aurora ~/Videos/podcast-ep12.mp4 6
/oslo-video:brands
/oslo-video:trilhas clinica-aurora buscar "lofi"
/oslo-video:modelo cortes opus
```

### 3.3 Pedidos em linguagem natural

Os comandos são atalhos. Você também pode pedir normalmente:

- "Edita esse vídeo pra Aurora no formato reels, com hook forte no começo." (arraste o arquivo para o chat ou cole o caminho)
- "Faz 5 cortes desse podcast pra Aurora e manda pro Kapwing."
- "Gera o projeto desse reel no CapCut."
- "A Aurora reclamou que as legendas estão grandes demais. Atualiza o Código."
- "Quais brands a gente tem cadastradas?"
- "Coloca uma trilha mais animada nesse reel." / "Essa música vira preferida da Aurora."
- "As referências da Aurora têm muito motion: o que precisamos instalar?"

## 4. Primeiro passo: cadastrar uma brand

Toda brand nova começa aqui. Leva de 15 a 30 minutos e só é feito uma vez.

### 4.1 O que preparar

- **Briefing:** o que é a brand, para quem fala e o que os vídeos precisam fazer.
- **Três a dez referências:** vídeos ou perfis que a brand admira, dizendo o que gosta em cada um. Arquivos de vídeo dão a análise mais precisa (o sistema mede o ritmo de cortes).
- **Identidade:** fontes (arquivos .ttf ou .otf), cores, logo, músicas que a brand já usa (com a licença).
- **Glossário:** nomes próprios, marcas e termos técnicos que aparecem nos vídeos, com a grafia certa.

### 4.2 Como funciona

1. Rode /oslo-video:nova-brand com o nome da brand.
2. O Orquestrador faz as perguntas do briefing em blocos curtos. Responda como numa conversa.
3. Envie as referências. Para cada vídeo ele mede ritmo, analisa enquadramento, legendas, trilha e grafismos (motion, animações) e estuda o roteiro.
4. Se as referências pedirem algo que o sistema ainda não faz (por exemplo, motion graphics), ele explica e sugere a ferramenta certa (seção 10). Nada é instalado sem o seu sim.
5. Ele monta o perfil sonoro e os grupos de trilhas preferidas da brand (seção 9).
6. Coloque os assets nas pastas que ele indicar (assets/fonts, assets/musicas, assets/logos).
7. Ele escreve o **Código de Edição** e mostra um resumo.
8. Peça os ajustes que quiser. Quando aprovar, o Código vira versão 1.0 e a brand está pronta.
9. Recomendado: faça uma peça-piloto e comente o resultado. Os comentários viram regras no Código.

> O Código fica em ~/[NOMEEMPRESA]-Video/brands/[BRAND]/codigo-de-edicao.md. Ele pode ser aberto e editado como qualquer documento, mas o caminho mais seguro é pedir a mudança ao Claude, que atualiza a versão e registra o motivo.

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
6. O sistema renderiza a versão final, entrega o resumo (com o crédito da trilha, se houver) e faz o backup no Drive.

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
- Escolhe a trilha do grupo preferido da brand, põe em loop e abaixa o volume dela quando alguém fala.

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

## 9. Trilhas sonoras

O sistema coloca trilha nos vídeos e aprende quais músicas cada brand prefere.

### 9.1 De onde vêm as músicas

| Fonte | Como entra | Licença |
|---|---|---|
| Biblioteca da brand | Já está em assets/musicas | A que foi registrada ao adicionar |
| Busca pública (Openverse) | O sistema busca, você ouve e escolhe | CC0 (livre) ou CC BY (livre com crédito) |
| YouTube Audio Library | Você baixa no YouTube Studio e envia o arquivo | A indicada na própria biblioteca |
| Músicas da própria brand | Você envia o arquivo | A que a brand tem |

A YouTube Audio Library não tem integração automática: baixe a faixa em YouTube Studio → Biblioteca de áudio e envie ao Claude dizendo a licença que aparece lá. Confira os termos antes de usar a faixa fora do YouTube (Instagram, TikTok).

> **Por que o Openverse.** Ele já reúne o acervo Creative Commons do Jamendo, do Freesound e de outras bibliotecas, sem chave e sem contrato. As APIs próprias do Jamendo e do Freesound são gratuitas só para uso não comercial: para usar em vídeos de clientes, é preciso negociar a licença com elas. O Pixabay não tem API de música. Para mais opções, há serviços pagos com API e licença comercial, como geradores de trilha por IA (Mubert, ElevenLabs Music); cada um entra como ferramenta extra (seção 10), com aprovação.

### 9.2 Buscar e adicionar

```
/oslo-video:trilhas clinica-aurora buscar "lofi"
```

O Claude mostra título, artista, duração, licença e um link para ouvir. Diga quais quer ("adiciona a 2 e a 4 no grupo calmas"): ele baixa para assets/musicas e registra a licença e o crédito na biblioteca da brand. Termos curtos em inglês funcionam melhor: lofi, corporate, acoustic, cinematic, upbeat, piano.

### 9.3 Grupos de trilhas preferidas

Cada brand tem grupos de músicas para usar sempre, por exemplo **calmas**, **energia** e **institucional**. O Código define o grupo padrão de cada lente.

```
/oslo-video:trilhas clinica-aurora preferidas
```

O Claude conduz a montagem dos grupos a partir do perfil sonoro das referências e grava no Código. Depois:

- Em cada vídeo, o sistema escolhe a trilha dentro do grupo: primeiro as mais aprovadas e, entre elas, a menos usada. Assim o grupo vai alternando.
- Quando o cliente aprova uma peça, a trilha ganha um ponto. Se reprovar por causa da música, ela sai de uso.
- Para pedir algo específico: "usa uma do grupo energia nesse" ou "troca a trilha por uma mais calma".

### 9.4 Crédito e direitos

- Músicas **CC BY** exigem crédito. A entrega traz o texto pronto ("Crédito da trilha") para colar na descrição do post ou do vídeo.
- O sistema não usa música sem licença registrada. Se a licença estiver como "VERIFICAR", ele pergunta antes de entregar.

## 10. Ferramentas extras: motion, animação e IA

Cada brand tem um estilo. Se as referências pedem algo que as formas 1, 2 e 3 não fazem, o sistema avisa e sugere a ferramenta certa.

| A referência tem… | Sugestão do sistema |
|---|---|
| Motion graphics, textos e logos animados, gráficos e números animados | HyperFrames ou Remotion (geram animações por código e o sistema encaixa no vídeo) |
| Vinhetas, capas e cards com o design da brand | Canva (integração oficial) |
| Cenas ou b-roll gerados por IA | Gerador de vídeo por IA (custo por geração) |
| Locução ou dublagem | ElevenLabs (integração oficial) |
| Color grading de cinema, LUTs | DaVinci Resolve |
| Templates de After Effects | Integração da comunidade (avaliar antes) |

Como funciona:

1. O sistema explica o que a referência pede, por que as formas atuais não entregam, qual ferramenta resolve, quanto custa e o que será instalado.
2. **Nada é instalado sem o seu sim.** Integrações oficiais têm preferência.
3. Com o sim, ele instala (ou mostra como você instala e conecta em /mcp) e testa com uma peça curta.
4. A ferramenta fica registrada no Código da brand (seção 12), e daí em diante os Agents a usam para aquela brand.

Você também pode perguntar: "as referências da Aurora têm muito motion: o que precisamos instalar?"

## 11. Feedback e evolução do Código

- **Ajuste de uma peça:** peça no chat. Vale só para aquela peça.
- **Ajuste permanente:** diga "isso vale sempre para a brand". O Código sobe de versão (1.0 → 1.1) e registra o aprendizado.
- **Nova referência:** "a Aurora quer seguir esse estilo agora" + o vídeo. O sistema analisa e propõe as mudanças no Código.
- **Ver o histórico:** "mostra os aprendizados da Aurora".

## 12. Onde ficam os arquivos

| Pasta | Conteúdo |
|---|---|
| ~/[NOMEEMPRESA]-Video/brands/[BRAND]/codigo-de-edicao.md | Código de Edição |
| ~/[NOMEEMPRESA]-Video/brands/[BRAND]/briefing.md | Briefing |
| ~/[NOMEEMPRESA]-Video/brands/[BRAND]/referencias/ | Referências e análises |
| ~/[NOMEEMPRESA]-Video/brands/[BRAND]/assets/ | Fontes, músicas, logos |
| ~/[NOMEEMPRESA]-Video/brands/[BRAND]/assets/musicas/biblioteca.json | Trilhas, licenças, créditos e grupos |
| ~/[NOMEEMPRESA]-Video/brands/[BRAND]/projetos/[DATA]-[NOME]/ | Cada trabalho: input, transcrições, edl, review, out |
| Meu Drive/[NOMEEMPRESA]-Video-backup/brands/ | Backup (cópia da pasta brands) |
| ~/.oslo-video.json | Configuração: empresa, pastas e modelo de cada Agent |

A pasta ~/[NOMEEMPRESA]-Video é a sugerida; vale a que foi escolhida no setup (seção 2.8).

## 13. Motor de edição (uso avançado)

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
| setup [--empresa X] [--home pasta] [--backup pasta] | Configura a empresa; sem argumentos, mostra e procura o Google Drive |
| config [model ou effort] [valor] [--agent X] | Mostra a configuração ou troca modelo/esforço de um Agent (padrão: todos) |
| backup [--brand X] | Copia o que é novo para a pasta de backup |
| music search "<termo>" [--min s] [-n 10] | Busca trilhas CC0/CC BY |
| music add <brand> <id, URL ou arquivo> [--grupo G] [--license L] | Adiciona trilha à biblioteca da brand |
| music list <brand> [--grupo G] | Lista trilhas e grupos |
| music group <brand> <id> <grupo> [--remove] | Põe ou tira uma trilha de um grupo |
| music pick <brand> [--grupo G] [--min s] | Escolhe a trilha para um vídeo |
| music approve <brand> <id> [--reject] | Registra aprovação ou reprovação da trilha |

Exemplos:

```
python3 oslo_video.py check
python3 oslo_video.py scenes referencia.mp4
python3 oslo_video.py transcribe bruto.mp4 -o transcript.json --lang pt
python3 oslo_video.py render edl/reel-01.json --preview
python3 oslo_video.py capcut edl/reel-01.json --name aurora-reel-01
python3 oslo_video.py music search "lofi" --min 60
python3 oslo_video.py backup --brand clinica-aurora
```

O formato da decisão de edição (EDL) está em skills/oslo-video/reference/edl.md.

## 14. Solução de problemas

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
| "backup não configurado" | Rode /oslo-video:setup e informe a pasta do Google Drive |
| Backup não aparece no Drive | Confira se o Google Drive para desktop está aberto e logado |
| As brands "sumiram" | O sistema está olhando outra pasta: peça "mostra a configuração do oslo video" e confira home_efetivo |
| Edição lenta numa pasta do Drive | Marque a pasta como disponível off-line |
| Busca de trilha sem resultado | Use uma ou duas palavras em inglês (lofi, corporate, cinematic) |
| O Claude diz que o Código não está aprovado | Revise e aprove o Código da brand (seção 4) |

## 15. Dicas para os melhores resultados

- **Grave com áudio limpo:** microfone perto da boca. A transcrição e as legendas dependem disso.
- **Envie o arquivo original:** sem compressão de WhatsApp ou redes sociais.
- **Deixe espaço em volta do rosto** se o vídeo for 16:9 e virar Reels: o reenquadramento corta as laterais.
- **Mantenha o glossário em dia:** nomes de pessoas, produtos e termos técnicos.
- **Dê feedback concreto:** "o hook demorou" é melhor que "não gostei". Cada feedback vira regra.
- **Monte os grupos de trilhas cedo:** com 5 a 10 músicas aprovadas por grupo, a trilha deixa de ser uma decisão a cada vídeo.
- **Comece pela forma 1** para validar o estilo da brand, depois leve para o CapCut ou o Kapwing se a equipe quiser finalizar à mão.
