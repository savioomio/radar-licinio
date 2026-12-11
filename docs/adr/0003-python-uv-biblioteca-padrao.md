# 0003. Python com uv e o mínimo de dependências

- Situação: Aceita
- Data: 2026-12-10

## Contexto

O agente roda sem supervisão a cada vez que o Mac liga. Cada dependência é
uma chance de quebra numa atualização e uma superfície de ataque. As tarefas
são simples: HTTP com JSON, SQLite, gerar uma imagem.

## Decisão

- Python 3.12+, gerenciado com [uv](https://docs.astral.sh/uv/) e
  `uv.lock` versionado (instalação reprodutível; o launchd usa
  `uv run --frozen --no-dev`).
- HTTP com `urllib` da biblioteca padrão, JSON lido com
  `parse_float=Decimal` para nenhum valor monetário passar por `float`.
- SQLite da biblioteca padrão.
- Única dependência de execução: **Pillow**, para a imagem do post.
- Qualidade: ruff (lint e formatação), mypy estrito, pytest; tudo no CI.

## Consequências

- Sem `requests`, `httpx`, ORM ou framework de CLI: um pouco mais de código
  próprio, bem menos a atualizar.
- Navegador automático (para o portal da Prefeitura) será uma dependência
  opcional, isolada na fonte que precisar dele.
