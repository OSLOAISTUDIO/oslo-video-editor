---
description: Mostra ou troca o modelo de cada Agent do OSLO. Video (editor, revisor-edicao, revisor-legenda, cortes ou todos).
argument-hint: [agent|todos] [opus|sonnet|haiku|fable] [low|medium|high|padrao]
model: claude-opus-5-5
---
Modelos dos Agents do OSLO. Video. Argumentos: $ARGUMENTS

1. Resolva `ENGINE` como na skill `oslo-video` (`python3 "<base da skill>/engine/oslo_video.py"`).
2. Sem argumento: rode `ENGINE config` e mostre uma tabela Agent · modelo · esforço (inclua o
   Orquestrador: Opus 5.5). Pare.
3. Agent válido: `editor`, `revisor-edicao`, `revisor-legenda`, `cortes` ou `todos`. Aceite os
   nomes falados ("revisor de vídeo" = revisor-edicao, "legenda"/"copy" = revisor-legenda).
   Se só vier o modelo, pergunte para qual Agent (ou todos).
4. `ENGINE config model <alias> --agent <agent>` e, se veio esforço, `ENGINE config effort <nível> --agent <agent>`
   (`padrao` volta ao esforço padrão do modelo).
5. Mostre a tabela atualizada.
6. Pedido para o **Orquestrador**: ele roda na conversa principal. Explique que os comandos e a
   skill fixam Opus 5.5 e que, para a conversa toda, o usuário usa `/model <alias>`.
