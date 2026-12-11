# 0001. Registrar decisões em ADR

- Situação: Aceita
- Data: 2026-12-10

## Contexto

O projeto é público e roda sozinho. Quem chegar depois (contribuidor, outro
município que queira copiar, ou um assistente de IA lendo o repositório)
precisa saber não só como o código é, mas por que é assim, inclusive o que
foi testado e descartado.

## Decisão

Toda decisão que afete fonte de dados, conteúdo publicado, segurança,
dependências ou forma de rodar vira um ADR em `docs/adr/`, no mesmo PR da
mudança.

## Consequências

- O histórico de decisões fica versionado junto do código.
- Mudar uma decisão exige escrever por quê, o que freia mudança impensada
  em pontos sensíveis (como o texto dos posts).
