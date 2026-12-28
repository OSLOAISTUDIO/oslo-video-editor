# OSLO Video Editor

Editor de reels gratuito e de código aberto que roda no seu computador. Você envia o vídeo bruto, escreve o que quer e recebe o reel pronto: cortes, zoom, legenda com a palavra falada em destaque e capa, na identidade da sua marca.

- **Um reel:** vídeo de até 5 minutos vira um reel vertical de até 120 segundos.
- **Vários cortes:** de um vídeo de até 90 minutos (podcast, aula, live) saem de 3 a 10 reels, com a câmera em quem está falando.
- **Ajuste por texto:** "legenda maior", "comece pela segunda frase", "menos zoom". Cada pedido cria uma versão, e as anteriores continuam guardadas.
- **Texto longe do rosto:** legenda e título desviam de quem fala, inclusive em close.
- **A IA que você preferir:** DeepSeek, Claude, OpenAI, Gemini, OpenRouter ou um modelo no seu computador.
- **Sem conta e sem senha:** o editor abre no navegador e só responde ao seu computador.

## Antes de instalar

| Você precisa de | Detalhe |
|---|---|
| Computador | Windows 10 ou 11, Mac com chip Apple (M1 ou mais novo) e macOS 15 ou mais novo, ou Linux de 64 bits |
| Memória e disco | 8 GB de memória e 5 GB livres |
| Uma IA | É ela que decide os cortes. Recomendamos o DeepSeek, pelo custo-benefício. A conta é sua, e você paga direto a quem oferece a IA |

O resto (Python, ffmpeg e bibliotecas) é baixado sozinho na primeira vez.

## Instalação

### 1. Baixe o editor

[**Baixe o arquivo ZIP**](https://github.com/OSLOAISTUDIO/oslo-video-editor/archive/refs/heads/main.zip) e extraia em uma pasta sua, por exemplo Documentos. Se você usa git:

```bash
git clone https://github.com/OSLOAISTUDIO/oslo-video-editor.git
```

### 2. Abra o editor

**Windows:** dê dois cliques em `iniciar.bat`. Se aparecer a tela azul do Windows, clique em **Mais informações** e em **Executar assim mesmo**.

**Mac:** abra o app **Terminal**, digite `sh` e um espaço, arraste o arquivo `iniciar.sh` para a janela e aperte Enter.

**Linux:** no terminal, dentro da pasta do editor:

```bash
sh iniciar.sh
```

Na primeira vez, os downloads levam alguns minutos. Depois o navegador abre em http://127.0.0.1:8765. Deixe a janela do programa aberta enquanto usa o editor.

### 3. Escolha a sua IA

A primeira tela do editor pergunta qual IA decide a edição. Você pode trocar quando quiser, em **IA**.

| Opção | O que você precisa |
|---|---|
| **DeepSeek** (recomendado) | Uma [chave do DeepSeek](https://platform.deepseek.com/api_keys) e crédito na conta, em **Top up** |
| **Claude Code, com a sua assinatura** | O Claude Code instalado e conectado ao editor. Não usa chave de API. Veja [como funciona](#use-pelo-claude-code) |
| **OpenAI, Google Gemini, Claude ou OpenRouter** | Uma chave de API do serviço. O editor mostra os modelos da sua conta para você escolher |
| **Outra, ou uma no seu computador** | O endereço de um serviço compatível com o formato da OpenAI. No Ollama, `http://localhost:11434/v1`, sem chave |

Ao salvar, o editor faz um pedido curto para conferir chave, saldo e modelo.

A qualidade dos cortes depende do modelo. Os pequenos, comuns em computador doméstico, erram mais e podem não dar conta da transcrição de um vídeo longo.

### 4. Cadastre a marca

São três passos: nome e público, visual da legenda (fonte, cores e logo) e ritmo da edição. Dá para mudar tudo depois.

### 5. Crie o primeiro reel

Escolha um vídeo, escreva o que você quer e clique em **Criar reel**. Na primeira edição, o editor baixa o modelo que transcreve a fala (1,5 GB), uma vez só.

Para abrir de novo outro dia, repita o passo 2. Para fechar, feche a janela do programa.

## Use pelo Claude Code

Com o editor aberto, rode uma vez:

```bash
claude mcp add --transport http --scope user oslo-editor http://127.0.0.1:8765/mcp
```

Depois é só pedir: "crie um reel com o vídeo que está em Downloads e deixe a legenda amarela".

**Para usar a sua assinatura do Claude no lugar de uma chave de API:** no editor, abra **IA** e escolha **Claude Code, com a sua assinatura**. A partir daí, cada edição espera o Claude decidir. Se ele já estiver na conversa em que você pediu o vídeo, continua sozinho. Se você criou o vídeo pela página, diga no Claude Code: "decida as edições pendentes do OSLO Video Editor". O consumo entra nos limites do seu plano.

## Seus dados

| O quê | Para onde vai |
|---|---|
| Vídeos, músicas e logo | Ficam no seu computador, na pasta `OSLO-Video-Editor` do seu usuário |
| Transcrição | É feita no seu computador |
| Texto da transcrição, dados da marca e seus pedidos | Vão para a IA que você escolheu, para ela decidir a edição. Com um modelo no seu computador, não saem dele |
| Chave da IA | Fica no arquivo `ia.json`, na mesma pasta |

A OSLO. não recebe nada disso. A internet também é usada para baixar os programas e o modelo de transcrição.

## Se algo der errado

| O que aparece | O que fazer |
|---|---|
| "A chave foi recusada" | Crie outra chave e cole em **IA** |
| "A sua conta está sem saldo" | Coloque crédito na conta da IA, ou escolha outra em **IA** |
| "Este modelo respondeu fora do formato" | Escolha um modelo maior |
| "Esperando o Claude Code decidir" | No Claude Code, peça: "decida as edições pendentes do OSLO Video Editor" |
| "O editor já está aberto, ou outro programa usa a porta 8765" | Abra http://127.0.0.1:8765. Se não for o editor, defina a variável `OSLO_EDITOR_PORTA` com outro número |
| Windows: "DLL load failed" | Instale o [Visual C++ Redistributable](https://aka.ms/vs/17/release/vc_redist.x64.exe) da Microsoft |
| A edição demora | A transcrição usa o processador. Defina `WHISPER_MODEL=small` antes de abrir: fica mais rápido e erra mais palavras |
| Outro erro | O motivo aparece na janela do programa. [Abra uma issue](https://github.com/OSLOAISTUDIO/oslo-video-editor/issues) com esse texto, sem a sua chave |

**Atualizar:** baixe o ZIP novo e use no lugar da pasta antiga (ou rode `git pull`). Seus vídeos ficam em outra pasta e continuam lá.

**Desinstalar:** apague a pasta do editor e a pasta `OSLO-Video-Editor`, que guarda os seus vídeos.

## Limites

- A tela é em português, e a transcrição é feita para vídeos falados em português.
- Se o rosto encostar na parte de baixo da tela no vídeo original, não sobra espaço e a legenda pode encostar nele.
- As edições rodam uma por vez. Um vídeo de 90 minutos pode passar de uma hora só na transcrição.
- O editor foi feito para uso no próprio computador. Não abra a porta dele para a internet: não há senha.

## Também neste repositório: kit de agentes para o Claude Code

Cinco agentes que editam reels e vídeos horizontais pela conversa, com um Código de Edição para cada marca e saída em MP4, CapCut, Kapwing ou Descript. Funciona separado do editor acima.

```
/plugin marketplace add OSLOAISTUDIO/oslo-video-editor
/plugin install oslo-video@oslo
```

[Instalação e comandos do kit](docs/KIT-CLAUDE-CODE.md) · [Manual em PDF](docs/OSLO-Video-Manual.pdf)

## Para quem programa

O editor é um servidor Python (`editor/`) com SQLite, ffmpeg, [faster-whisper](https://github.com/SYSTRAN/faster-whisper) e detecção de quem fala ([YuNet](https://github.com/opencv/opencv_zoo) e [Light-ASD](https://github.com/Junhua-Liao/Light-ASD)). A página fica em `editor/web` e já vem compilada em `editor/site`.

```bash
cd editor && uv run --with-requirements server.py --python 3.13 python -m unittest
```

```bash
cd editor/web && npm install && npm run build
```

Contribuições são bem-vindas: abra uma issue contando o problema antes de mandar uma mudança grande.

## Licença

[MIT](LICENSE). Você pode usar, mudar, distribuir e vender, mantendo o aviso de autoria. O nome e o logo da OSLO. são marcas da empresa e ficam fora da licença.

Os componentes de terceiros mantêm as próprias licenças: [modelos](editor/models/LICENSES.md) (MIT), [fontes](editor/fonts/OFL.txt) (SIL OFL) e [bibliotecas da página](editor/web/public/licencas.txt). O ffmpeg e as bibliotecas do Python são baixados na instalação, direto de quem os publica.

Feito pela [OSLO.](https://oslostudio.com.br)
