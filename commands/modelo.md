---
description: Troca o modelo dos Agents do OSLO. Video (opus, sonnet ou fable) e, opcionalmente, o esforço.
argument-hint: <opus|sonnet|fable> [low|medium|high]
---
Troque o modelo dos Agents do OSLO. Video para: $ARGUMENTS

1. Resolva `ENGINE` como na skill `oslo-video` (`python3 "<base da skill>/engine/oslo_video.py"`).
2. Sem argumento: rode `ENGINE config` e mostre modelo e esforço atuais. Pare.
3. Com argumento: `ENGINE config model <alias>` e, se veio esforço, `ENGINE config effort <nível>`.
4. Confirme: "Agents do OSLO. Video agora usam <model_id>, esforço <effort>." e lembre que a
   conversa principal segue o modelo da sessão — para trocar também, use `/model`.
