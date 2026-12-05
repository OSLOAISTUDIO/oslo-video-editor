# OSLO. Video — Especificação do Sistema de Edição de Vídeo

Ferramenta proprietária da OSLO. · Versão 1.2 · Dezembro de 2026

Repositório: github.com/OSLOAISTUDIO/oslo-video-editor

## 1. Visão geral

O OSLO. Video é um sistema de edição de vídeo que roda dentro do Claude (Claude Code, terminal ou app desktop) a partir de pedidos em linguagem natural. Ele é composto por cinco Agents especializados, trabalha em duas lentes de edição (Reels e Long), atende várias brands ao mesmo tempo e segue, para cada brand, um Código de Edição próprio que funciona como a bíblia de estilo daquela marca.

A edição pode ser executada de quatro formas, todas a partir da mesma decisão de edição (EDL):

- **Claude (local):** o próprio sistema renderiza o MP4 final com ffmpeg.
- **Kapwing (online, integração oficial):** o sistema envia a montagem para um editor online parecido com o CapCut, via MCP oficial, e a equipe pode continuar editando no navegador.
- **CapCut (app):** o sistema cria um projeto nativo do CapCut, que abre pronto no aplicativo.
- **Descript (online, integração oficial):** edição baseada em texto, indicada para vídeos longos.

### 1.1 Objetivos

- Transformar um pedido ("faz um reel desse vídeo para a Aurora") em uma peça pronta, no padrão da brand, sem retrabalho.
- Garantir consistência: todo vídeo de uma brand segue o mesmo Código de Edição, e cada aprovação ou reprovação do cliente vira regra.
- Escalar a produção de cortes: de um vídeo longo para vários shorts com os melhores momentos.
- Não prender a OSLO a uma ferramenta: a decisão de edição é independente do editor que a executa.

### 1.2 Fora do escopo (v1)

- Geração de vídeo por IA (imagens ou cenas sintéticas).
- Publicação automática nas redes sociais.
- Color grading avançado e motion graphics complexos (podem ser feitos no editor externo).

## 2. Arquitetura

O sistema separa **decidir** de **executar**. Os Agents decidem e escrevem a decisão como uma EDL (Edit Decision List) em JSON. Os backends executam a EDL.

| Camada | Componente | Função |
|---|---|---|
| Conversa | Agent Orquestrador | Recebe o pedido, identifica brand, lente e backend, conduz o fluxo |
| Decisão | Editor, Revisores, Cortes | Produzem e auditam a EDL e o vídeo |
| Regra | Código de Edição da brand | Define estilo, ritmo, legendas, proibições e aprendizados |
| Execução | Engine (ffmpeg), CapCut, Kapwing, Descript | Transformam a EDL em vídeo ou projeto editável |
| Dados | Pasta da brand | Briefing, referências, assets, Código, projetos |

### 2.1 Por que o Orquestrador é uma skill

No Claude Code, um subagent não pode chamar outro subagent. Por isso o Orquestrador roda na conversa principal (como skill `oslo-video`) e chama os quatro especialistas como subagents. Isso também permite que ele converse com o usuário durante o briefing e nas aprovações.

### 2.2 Estrutura do repositório

| Caminho | Conteúdo |
|---|---|
| .claude-plugin/ | Manifesto do plugin e do marketplace (instalação com um comando) |
| .mcp.json | Servidores MCP oficiais do Kapwing e do Descript |
| agents/ | Os quatro Agents especialistas |
| commands/ | Atalhos: setup, nova-brand, editar, cortes, trilhas, modelo, brands |
| skills/oslo-video/SKILL.md | Agent Orquestrador e fluxos |
| skills/oslo-video/engine/ | Engine em Python (ffmpeg, transcrição, CapCut, trilhas, setup e backup) e testes |
| skills/oslo-video/templates/ | Template do Código de Edição |
| skills/oslo-video/reference/ | Formato da EDL |
| docs/ | Esta especificação (MD, DOCX, PDF) e o manual de uso (PDF) |

## 3. Os Agents

### 3.1 Agent Orquestrador

**Papel:** ponto de entrada de todo pedido. Garante que a brand tem um Código de Edição aprovado, chama os especialistas na ordem certa, aplica os portões de qualidade e entrega.

**Responsabilidades:**

- Identificar brand, lente (Reels ou Long), backend e arquivos do pedido.
- Conduzir o onboarding de novas brands: briefing, coleta e análise de referências, redação do Código de Edição e aprovação.
- Montar o brief de cada Agent com tudo o que ele precisa (os Agents não veem a conversa).
- Limitar as correções a duas rodadas por portão; na terceira, levar a decisão ao usuário.
- Registrar aprendizados no Código de Edição a cada aprovação ou reprovação do cliente.

**Regras de ouro:** sem Código aprovado, nada é editado; uma brand nunca usa o Código, os assets ou os aprendizados de outra.

### 3.2 Agent Editor de Vídeo

**Papel:** transforma o vídeo bruto, o pedido e o Código de Edição em EDL, renderiza o preview e explica as decisões.

**Entradas:** vídeo bruto, transcrição revisada, pedido literal, Código de Edição, parecer do revisor (em rodadas de correção).

**Lente Reels:** hook nos 3 primeiros segundos, cortes de silêncio, respiração, repetição e vícios de fala, ritmo do Código, punch-ins para disfarçar jump cuts, reenquadramento 9:16 com foco no rosto, hook e CTA na tela quando o Código pedir, duração dentro do alvo.

**Lente Long:** preserva o raciocínio completo, corta erros e silêncios longos, cold open quando o Código pedir, enquadramento 16:9, legendas em arquivo .srt por padrão e lista de capítulos.

**Saídas:** EDL por peça, preview em MP4, folha de contato (frames) e relatório de decisões e dúvidas.

### 3.3 Agent Revisor da Edição

**Papel:** audita o vídeo renderizado (ou exportado de um editor externo) contra o Código e o pedido. Não edita: manda corrigir.

**Como revisa:** lê o Código e a EDL; confere resolução, duração e áudio; analisa folha de contato e frames dos momentos críticos; lê a transcrição remapeada para julgar a narrativa; mede o ritmo de cortes.

**Checklist:** pedido atendido; hook; duração; ritmo dentro de ±20% do Código; nenhuma frase cortada no meio; enquadramento; legendas e textos nas safe zones; estilo de legenda conforme o Código; música e volume; nada da lista "Proibido"; aprendizados respeitados.

**Saída:** APROVADO ou REPROVADO, nota de 0 a 10 e correções exatas por campo da EDL (por exemplo, "segments[3].end 41.20 → 40.85").

### 3.4 Agent Revisor de Legenda e Ortografia

**Papel:** garante texto sem erro em duas fases.

**Fase 1, transcrição (antes da edição):** corrige palavra por palavra ortografia, acentuação, glossário da brand, nomes próprios, marcas, números e pontuação, sem alterar os tempos. Marca dúvidas e sugere termos novos para o glossário.

**Fase 2, final (depois do render ou export):** confere legendas, quebras de linha, caixa alta e textos na tela, olhando os frames para checar legibilidade, safe zones e sincronia.

**Regra:** qualquer erro de ortografia, nome próprio ou marca reprova a peça.

### 3.5 Agent de Cortes

**Papel:** encontra, em vídeos longos, os trechos que funcionam sozinhos como shorts e servem à estratégia da brand.

**Método:** lê a transcrição completa; mapeia candidatos (opinião forte, dado surpreendente, história com virada, erro comum e solução, frase de efeito, resposta a uma dor do público, momento emocional); define início e fim em limites de frase; dá nota de 0 a 10 em Hook, Autossuficiência, Valor, Fit com a brand e Final; descarta média abaixo de 6 e ideias repetidas.

**Saídas:** ranking em cortes.md (nota, tempos, duração, título, hook sugerido, justificativa) e uma EDL Reels por corte, que segue para o Editor polir.

## 4. As duas lentes

| Aspecto | Reels (short content) | Long (YouTube) |
|---|---|---|
| Formato | 1080×1920, 9:16 | 1920×1080, 16:9 |
| Duração típica | 20 a 60 s | 8 a 60 min |
| Abertura | Hook em até 3 s | Cold open de até 30 s |
| Ritmo | Alto: corta silêncio a partir de ~0,35 s | Respira: corta silêncio a partir de ~0,8 s |
| Zoom | Punch-ins frequentes (1,1 a 1,25) | Só para ênfase |
| Reenquadramento | Preencher (fill) ou fundo desfocado | Encaixar (fit) |
| Legendas | Queimadas, 2 a 4 palavras, palavra ativa destacada | Arquivo .srt (ou queimadas, se o Código pedir) |
| Textos na tela | Hook, ênfases, CTA | Lower thirds, capítulos |
| Safe zones | Livres os 250 px de baixo e 200 px de cima | Livres os últimos 20 s (end screen) |
| Loudness | −14 LUFS | −14 LUFS |

Os valores acima são o padrão. O Código de Edição de cada brand sobrescreve qualquer um deles.

## 5. Multi-brand e o Código de Edição

### 5.1 Estrutura de uma brand

Cada brand vive em uma pasta própria, [pasta raiz]/brands/[BRAND]/. A pasta raiz é escolhida no setup de cada empresa (sugestão: ~/[NOMEEMPRESA]-Video) e pode ser local, Google Drive, Dropbox, OneDrive ou servidor da rede (ver 6.5):

| Item | Conteúdo |
|---|---|
| codigo-de-edicao.md | A bíblia da brand (status, versão, regras, parâmetros técnicos, aprendizados) |
| briefing.md | Respostas do briefing |
| referencias/ | Links e arquivos de referência, com a análise de cada um |
| assets/ | Logos, fontes e músicas (com biblioteca.json: licença, crédito, grupos, aprovações) |
| projetos/<data>-<nome>/ | Bruto, transcrições, EDLs, revisões e saídas de cada trabalho |

### 5.2 Onboarding (Fluxo A)

O sistema sempre pede briefing e referências antes de editar para uma brand nova:

1. **Briefing:** o que é a brand e para quem fala; objetivo dos vídeos; plataformas e lentes; três adjetivos da edição e o que ela nunca pode parecer; quem aparece e como é gravado; identidade visual (fontes, cores, logo, músicas); glossário; o que é um bom corte e temas proibidos; backend preferido.
2. **Referências (3 a 10):** para cada vídeo de referência o sistema mede o ritmo (cortes por minuto e duração média de plano), gera uma folha de contato para analisar enquadramento, legenda, cor, textos e grafismos (motion, animações), transcreve a fala para entender a estrutura do hook e do roteiro e anota o perfil sonoro.
3. **Lacunas e trilhas:** o que as referências pedem e os backends não fazem vira sugestão de ferramenta extra (6.7); o perfil sonoro vira grupos de trilhas preferidas (6.6).
4. **Código de Edição:** o Orquestrador escreve o Código inteiro, incluindo o bloco técnico em YAML coerente com o que foi medido nas referências.
5. **Aprovação:** o usuário revisa um resumo; o Código só passa a valer com status "aprovado" (versão 1.0).
6. **Piloto (recomendado):** uma primeira peça com registro de aprendizados.

### 5.3 Seções do Código de Edição

| Seção | Conteúdo |
|---|---|
| 1. Essência | Propósito, adjetivos, o que a edição é e nunca é, público |
| 2. Referências analisadas | O que extrair e o que não copiar de cada uma, ritmo medido |
| 3. Lente Reels | Duração, hook, ritmo, zoom, reenquadramento, legendas, safe zones, textos, música, CTA, proibições |
| 4. Lente Long | Duração, estrutura, ritmo, B-roll, lower thirds, legendas, música, loudness, capítulos, proibições |
| 5. Legendas e ortografia | Idioma, glossário, nomes e marcas, termos sensíveis, números, pontuação, vícios de fala |
| 6. Cortes | O que é um bom momento, temas prioritários e proibidos, duração, quantidade |
| 7. Editores externos | Brand kit e templates no Kapwing, Descript e CapCut |
| 8. Assets | Logos, fontes, músicas, LUT |
| 9. Parâmetros técnicos | Bloco YAML lido pelo Editor para montar a EDL |
| 10. Aprendizados | Changelog de decisões aprovadas ou reprovadas, que viram regra |
| 11. Trilha sonora | Perfil sonoro, grupos de trilhas preferidas, licenças aceitas, onde vai o crédito |
| 12. Ferramentas extras | Ferramentas e MCPs aprovados para a brand e como os Agents os usam |

### 5.4 Evolução do Código (Fluxo E)

Mudança de estilo, feedback recorrente ou nova referência atualizam o Código: a versão sobe (1.0 → 1.1), a mudança é registrada em Aprendizados e as próximas peças seguem a nova versão.

## 6. Fluxos de trabalho

### 6.1 Edição (Fluxo B)

1. Orquestrador identifica brand, lente, backend e arquivo, e cria a pasta do projeto.
2. Engine analisa o bruto e transcreve a fala com tempo por palavra.
3. Revisor de Legenda corrige a transcrição (fase 1).
4. Editor cria a EDL e o preview.
5. Revisor da Edição aprova ou devolve correções (até duas rodadas).
6. Revisor de Legenda confere o texto final (fase 2).
7. Execução final no backend escolhido.
8. Entrega com resumo das decisões e registro de aprendizados.

### 6.2 Cortes (Fluxo C)

1. Projeto, transcrição revisada e mapa de silêncios do vídeo longo.
2. Agent de Cortes entrega o ranking e uma EDL por corte.
3. O usuário escolhe quais cortes seguem (padrão: nota 7 ou mais).
4. Cada corte passa por Editor, Revisor da Edição e Revisor de Legenda, em paralelo entre cortes.

### 6.3 Portões de qualidade

| Portão | Responsável | Reprova quando |
|---|---|---|
| Transcrição | Revisor de Legenda | Erro de grafia, nome próprio, marca ou glossário |
| Edição | Revisor da Edição | Falha em pedido, hook, frase cortada, enquadramento ou item proibido |
| Texto final | Revisor de Legenda | Erro de texto, legenda ilegível ou fora da safe zone |

Máximo de duas rodadas de correção por portão; na terceira reprovação o usuário decide.

### 6.4 Formato de entrega

Toda entrega informa brand, lente, backend e versão do Código; caminhos dos arquivos (MP4, projeto no CapCut, link do Kapwing ou Descript, .srt); duração, número de cortes e de rodadas de revisão; trilha usada, licença e crédito; pasta e resultado do backup; decisões principais; pendências; aprendizados registrados.

### 6.5 Setup, armazenamento e backup (Fluxo 0)

O sistema é entregue a outras empresas. Na primeira execução, o Orquestrador exige o setup: um passo a passo guiado em oito etapas (dependências, empresa, pasta raiz, backup, modelos, formas de editar com login de Kapwing/Descript em /mcp, teste das trilhas, checklist final com pendências). Nenhuma chave de API é pedida no chat: o Openverse é anônimo (100 buscas/min, 1.000/dia) e os demais serviços usam login na tela oficial. O setup grava ~/.oslo-video.json:

| Campo | Pergunta | Padrão |
|---|---|---|
| empresa | Nome da empresa | — |
| home | Onde salvar brands e vídeos | ~/[NOMEEMPRESA]-Video |
| backup | Pasta de backup na nuvem | Google Drive para desktop: Meu Drive/[NOMEEMPRESA]-Video-backup |
| agents | Modelo e esforço de cada Agent | ver 6.8 |

A pasta raiz segue a prioridade: variável OSLO_VIDEO_HOME, depois o campo home do setup, depois ~/OSLO-Video. O setup detecta o Google Drive para desktop no macOS (~/Library/CloudStorage/GoogleDrive-*) e no Windows (unidade com "Meu Drive"). Ao fim de cada entrega o Orquestrador roda o backup da brand: cópia incremental (só o que é novo ou mudou), sem nunca apagar nada no destino; falha de backup é avisada e não bloqueia a entrega. GitHub é indicado só para versionar textos (Códigos, briefings, bibliotecas), com vídeos no .gitignore.

### 6.6 Trilhas sonoras (Fluxo G)

| Fonte | Integração | Licenças |
|---|---|---|
| Biblioteca da brand | assets/musicas/biblioteca.json | Registrada em cada faixa |
| Openverse (agrega Jamendo, Freesound e outros) | API pública, sem chave | CC0 e CC BY |
| Jamendo / Freesound direto | Não implementado: API gratuita só para uso não comercial | Exige contrato comercial |
| Pixabay | Não implementado: a API não cobre música | — |
| YouTube Audio Library | Sem API pública: download manual e registro | A indicada na biblioteca |
| Músicas da brand | Arquivo enviado | A informada |

Cada faixa guarda licença, fonte, link, texto de crédito, tags, grupos, aprovações, reprovações e usos. Grupos de trilhas preferidas (por exemplo calmas, energia, institucional) são definidos por brand, com grupo padrão por lente no YAML do Código. A escolha automática (music pick) filtra pelo grupo, descarta reprovadas, prefere as mais aprovadas e, no empate, a menos usada, para o grupo rotacionar. A aprovação ou reprovação do cliente atualiza a faixa. Faixa sem licença clara bloqueia a entrega; CC BY gera o crédito na entrega.

### 6.7 Ferramentas extras (Fluxo H)

O sistema é customizável por brand. Quando as referências ou o pedido exigem algo que os backends não fazem, o Orquestrador compara com uma tabela de capacidades e sugere a ferramenta: motion graphics e tipografia animada (HyperFrames, Remotion), design de vinhetas e cards (Canva, MCP oficial), b-roll gerado por IA, locução (ElevenLabs, MCP oficial), color grading (DaVinci Resolve), templates de After Effects (MCP comunitário). Regras: explicar o porquê, o custo e o que será instalado; nunca instalar sem um sim explícito; preferir MCP oficial; testar com uma peça curta; registrar na seção 12 do Código, que passa a valer só para aquela brand.

### 6.8 Modelos dos Agents

| Agent | Modelo | Esforço | Por quê |
|---|---|---|---|
| Orquestrador | Claude Opus 5.5 | o da sessão | Conduz o cliente, decide fluxo e qualidade |
| Editor de Vídeo | Claude Opus 5.5 | médio | Decisões criativas da edição |
| Revisor da Edição | Claude Sonnet 5.5 | médio | Auditoria contra checklist do Código |
| Revisor de Legenda e Ortografia | Claude Haiku 5.5 | padrão do modelo | Correção de texto bem delimitada, volume alto |
| Cortes | Claude Sonnet 5.5 | médio | Leitura de transcrições longas e ranking |

Os quatro Agents especialistas declaram modelo e esforço no frontmatter. A empresa troca cada um com /oslo-video:modelo <agent ou todos> <opus, sonnet, haiku ou fable> [esforço], que grava o mapa agents em ~/.oslo-video.json; o Orquestrador lê essa configuração e passa model e effort em cada chamada de Agent, o que tem prioridade sobre o frontmatter. O Orquestrador fixa Opus 5.5 no frontmatter da skill e dos comandos (vale no turno em que são chamados); para a conversa inteira, a sessão deve estar em Opus (/model opus), e o Orquestrador avisa quando não está.

## 7. Backends de execução

### 7.1 Claude (local, ffmpeg)

O engine renderiza a EDL em MP4 final: cortes com micro-fades de áudio para evitar estalos, punch-in com ponto de foco, reenquadramento (fill, fit ou fundo desfocado), legendas queimadas com a palavra ativa destacada (libass), textos na tela com caixa, música em loop com ducking automático sob a voz, normalização a −14 LUFS e exportação H.264/AAC com faststart. Também gera .ass e .srt da timeline editada. É o backend mais rápido, totalmente automático e sem custo de licença.

### 7.2 Kapwing (online, MCP oficial) — terceira via

O CapCut não oferece API pública de edição. Para ter um editor tão prático quanto o CapCut e com integração oficial com o Claude, o sistema usa o Kapwing: editor de vídeo no navegador, com templates, redimensionamento 9:16, legendas animadas, brand kit e edição em equipe, que publica um servidor MCP oficial (www.kapwing.com/mcp, autenticação OAuth com a conta, sem chave de API).

**Como funciona:** o engine faz a montagem determinística (cortes, zoom, reenquadramento e loudness exatos, sem legenda queimada); o Orquestrador envia a montagem, o .srt revisado, a música e os assets ao Kapwing pelo MCP; aplica brand kit, template de legenda, textos e CTA conforme a seção 7 do Código; exporta, baixa o MP4 e passa pelos dois revisores. A entrega inclui o link do projeto online, para ajustes manuais da equipe.

**Descript** fica disponível pelo mesmo mecanismo (api.descript.com/v2/mcp), indicado para a lente Long: edição por texto, remoção de vícios de fala e exportação de timeline para Premiere ou DaVinci Resolve.

Os dois servidores vêm configurados no plugin (.mcp.json). Basta autenticar uma vez. O uso consome créditos ou minutos do plano da conta conectada; o sistema pede confirmação antes de ações que gastam créditos, publicam ou compartilham.

### 7.3 CapCut (app, projeto nativo)

Sem API oficial, a integração escreve um projeto nativo na pasta de rascunhos do CapCut usando a biblioteca open-source pycapcut (versão 0.0.4 fixada). O projeto abre no CapCut com cortes, reenquadramento, zoom, legendas como texto editável, títulos e música na timeline. Com permissão de controle do computador, o Claude também pode operar o app: abrir o projeto, aplicar o template de legenda da brand, conferir a timeline e exportar.

**Limites:** rascunhos validados pelo autor da biblioteca no CapCut para Windows (no Mac, testar com a versão instalada); exportação é manual ou via controle de tela; destaque palavra a palavra e ducking ficam a cargo de templates do CapCut; a automação de rascunhos não é oficial e os termos do CapCut restringem automação, então o uso é uma decisão da OSLO.

### 7.4 Comparativo

| Recurso | Claude | Kapwing | CapCut | Descript |
|---|---|---|---|---|
| Integração | Local, nativa | MCP oficial | Rascunho não oficial | MCP oficial |
| Edição manual depois | Não (refaz a EDL) | Sim, no navegador | Sim, no app | Sim, por texto |
| Legenda com destaque | Automática | Templates | Templates | Templates |
| Exportação | Automática | Via MCP | Manual ou controle de tela | Via MCP (publicação) |
| Custo | Zero | Plano Kapwing | CapCut (Pro opcional) | Plano Descript |
| Melhor para | Volume e padronização | Reels com toque humano | Times que já usam CapCut | Long e podcasts |

## 8. Engine e formato EDL

### 8.1 Comandos do engine

| Comando | Função |
|---|---|
| check | Verifica ffmpeg com libass, faster-whisper e pycapcut |
| brands / init-brand | Lista brands; cria a estrutura de uma brand nova |
| probe | Duração, resolução, fps, áudio (corrige vídeos de celular rotacionados) |
| silences | Mapa de silêncios para cortes |
| scenes | Ritmo de corte de uma referência (cortes por minuto, plano médio) |
| contact / frames | Folha de contato e frames para revisão visual |
| transcribe | Transcrição com tempo por palavra (faster-whisper) + .srt |
| render | EDL → MP4 (com --preview para versões rápidas) |
| capcut | EDL → projeto nativo do CapCut (com --dry-run para ver o plano) |
| setup / config | Configuração da empresa: pasta raiz, backup e modelo/esforço por Agent |
| backup | Cópia incremental das brands para a pasta de backup |
| music search / add / list / group / pick / approve | Busca CC0/CC BY, biblioteca da brand, grupos preferidos, escolha e aprovação |

### 8.2 EDL

A EDL descreve uma peça: vídeo de origem, saída, lente, reenquadramento, lista de segmentos do bruto (início, fim, zoom, foco), legendas (transcrição revisada e estilo), textos na tela, música e loudness. As legendas são escritas no tempo do bruto e o engine as remapeia para a timeline editada. O formato completo está em skills/oslo-video/reference/edl.md.

## 9. Instalação

1. Instalar o Claude Code.
2. Instalar ffmpeg com libass (macOS: brew install ffmpeg-full), Python 3.9+ e faster-whisper.
3. Opcional: pycapcut==0.0.4 para o backend CapCut.
4. No Claude Code: /plugin marketplace add OSLOAISTUDIO/oslo-video-editor e /plugin install oslo-video@oslo.
5. Opcional: autenticar Kapwing e Descript em /mcp.
6. Rodar /oslo-video:setup: empresa, pasta raiz, backup no Google Drive, conferência dos modelos.
7. Verificar com "checa a instalação do oslo video".

Comandos: /oslo-video:setup, /oslo-video:nova-brand, /oslo-video:editar, /oslo-video:cortes, /oslo-video:trilhas, /oslo-video:modelo, /oslo-video:brands, ou pedidos em linguagem natural.

## 10. Riscos e decisões em aberto

| Risco | Impacto | Mitigação |
|---|---|---|
| CapCut muda o formato de rascunho ou criptografa | Backend CapCut para de abrir projetos | Versão da biblioteca fixada; Kapwing e Claude como alternativas |
| Termos do CapCut sobre automação | Risco contratual | Uso opcional; decisão da OSLO; Kapwing como via oficial |
| Ferramentas MCP de Kapwing/Descript mudam | Fluxo precisa de ajuste | Orquestrador lista as ferramentas do servidor antes de agir |
| Créditos de planos online | Custo variável | Confirmação antes de ações que gastam créditos |
| Transcrição erra nomes próprios | Legenda errada | Revisor de Legenda com glossário da brand |
| Gosto subjetivo | Retrabalho | Código de Edição com aprendizados e piloto por brand |
| Licença de música mal registrada | Remoção do vídeo ou bloqueio de áudio | Licença obrigatória por faixa; VERIFICAR bloqueia a entrega; crédito CC BY na entrega |
| Termos da YouTube Audio Library fora do YouTube | Uso indevido em outras redes | Usuário confere os termos ao registrar a faixa |
| Drive desconectado ou sem espaço | Backup incompleto | Backup incremental reexecutável; aviso na entrega |
| Ferramenta extra de terceiros | Custo, segurança | Instalação só com aprovação; MCP oficial preferido |

## 11. Roadmap

- v1.1: setup por empresa, backup no Google Drive, trilhas sonoras com grupos preferidos, ferramentas extras por brand.
- v1.2 (esta versão): modelo e esforço por Agent (Opus, Sonnet, Haiku), configurável pela empresa.
- v1.3: biblioteca de presets por plataforma (TikTok, Shorts, LinkedIn).
- v1.4: B-roll automático a partir de banco de imagens da brand.
- v1.5: relatório de desempenho dos cortes publicados alimentando os critérios do Agent de Cortes.
