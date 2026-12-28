# OSLO Video Editor

Editor de reels gratuito e de código aberto que roda no seu computador. Você envia o vídeo bruto, escreve o que quer e recebe o reel pronto: cortes, zoom, legenda com a palavra falada em destaque e capa, na identidade da sua marca.

- **Um reel:** vídeo de até 5 minutos vira um reel vertical de até 120 segundos.
- **Vários cortes:** de um vídeo de até 90 minutos (podcast, aula, live) saem de 3 a 10 reels, com a câmera em quem está falando.
- **Ajuste por texto:** "legenda maior", "comece pela segunda frase", "menos zoom". Cada pedido cria uma versão, e as anteriores continuam guardadas.
- **Sem conta e sem senha:** o editor abre no navegador e só responde ao seu computador.

## Antes de instalar

| Você precisa de | Detalhe |
|---|---|
| Computador | Windows 10 ou 11, Mac com chip Apple (M1 ou mais novo) e macOS 15 ou mais novo, ou Linux de 64 bits |
| Memória e disco | 8 GB de memória e 5 GB livres |
| Chave do DeepSeek | A IA que decide os cortes. A conta é sua, e você paga direto ao DeepSeek pelo que usar |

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

### 3. Conecte a sua chave do DeepSeek

1. Entre em [platform.deepseek.com](https://platform.deepseek.com/api_keys) e crie uma chave em **API keys**.
2. Coloque crédito em **Top up**.
3. Cole a chave na primeira tela do editor. Ele confere na hora se ela funciona.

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

## Seus dados

| O quê | Para onde vai |
|---|---|
| Vídeos, músicas e logo | Ficam no seu computador, na pasta `OSLO-Video-Editor` do seu usuário |
| Transcrição | É feita no seu computador |
| Texto da transcrição, dados da marca e seus pedidos | Vão para o DeepSeek, com a sua chave, para a IA decidir a edição |
| Chave do DeepSeek | Fica no arquivo `chave-deepseek.txt`, na mesma pasta |

A OSLO. não recebe nada disso. A internet também é usada para baixar os programas e o modelo de transcrição.

## Se algo der errado

| O que aparece | O que fazer |
|---|---|
| "O DeepSeek recusou a chave" | Crie outra chave e cole em **Chave de IA** |
| "Sem saldo" | Coloque crédito na sua conta do DeepSeek |
| "O editor já está aberto, ou outro programa usa a porta 8765" | Abra http://127.0.0.1:8765. Se não for o editor, defina a variável `OSLO_EDITOR_PORTA` com outro número |
| Windows: "DLL load failed" | Instale o [Visual C++ Redistributable](https://aka.ms/vs/17/release/vc_redist.x64.exe) da Microsoft |
| A edição demora | A transcrição usa o processador. Defina `WHISPER_MODEL=small` antes de abrir: fica mais rápido e erra mais palavras |
| Outro erro | O motivo aparece na janela do programa. [Abra uma issue](https://github.com/OSLOAISTUDIO/oslo-video-editor/issues) com esse texto, sem a sua chave |

**Atualizar:** baixe o ZIP novo e use no lugar da pasta antiga (ou rode `git pull`). Seus vídeos ficam em outra pasta e continuam lá.

**Desinstalar:** apague a pasta do editor e a pasta `OSLO-Video-Editor`, que guarda os seus vídeos.

## Limites

- A tela é em português, e a transcrição é feita para vídeos falados em português.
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
