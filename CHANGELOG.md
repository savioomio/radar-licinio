# Changelog

Todas as mudanças relevantes do projeto ficam registradas aqui.

O formato segue o [Keep a Changelog](https://keepachangelog.com/pt-BR/1.1.0/)
e o projeto usa [Versionamento Semântico](https://semver.org/lang/pt-BR/).

## [Não lançado]

### Adicionado

- Fonte de empenhos do portal da transparência da Solar Informática, com
  conferência no detalhe público de cada empenho e link do detalhe no post.
- Regra de pessoa física: sem post individual, sem nome e sem CPF guardados;
  só valor, data, órgão e natureza para totais (ADR 0010).
- Post de empenho: número do empenho, natureza, processo, contrato, fonte do
  recurso e explicação curta do que é empenho.
- Opção `--fonte` e execução registrada por fonte (uma falha não para a outra).

### Mudado

- Cliente HTTP genérico (`requisitar`) com POST, cabeçalhos e ritmo comum.
- O estado em SQLite migra sozinho bancos da v0.1.

### Documentação

- Endereço do e-SIC, defeito do formulário e envio do pedido pela LAI por e-mail.
- Fonte da despesa identificada e validada: sistema da Solar Informática, com exportação em CSV/JSON/XML.

## [0.1.0] - 2026-12-10

### Adicionado

- Projeto Python com `uv`, ruff, mypy e pytest; CI no GitHub Actions.
- Módulo de formatação: moeda em `Decimal`, datas e documento com CPF mascarado.
- Arquivos da comunidade: guia de contribuição, código de conduta, política
  de segurança, modelos de issue e de pull request.
- Fonte PNCP: contratações dos órgãos municipais com resultado homologado,
  um gasto por contratação e fornecedor.
- Conferência de cada gasto novo na fonte antes de gerar o post.
- Post local para revisão: imagem 1080 × 1350, legenda e dados exatos.
- Estado em SQLite para nunca repetir gasto.
- Comando `radar-licinio` (`rodar`, `estado`) e agente do launchd (login e
  08:00) com instalador.
- Cliente HTTP com intervalo mínimo entre chamadas e espera no HTTP 429.
- Documentação: fontes de dados com validação, arquitetura, operação, modelo
  de pedido pela LAI e ADRs 0001 a 0009.

[Não lançado]: https://github.com/savioomio/radar-licinio/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/savioomio/radar-licinio/releases/tag/v0.1.0
