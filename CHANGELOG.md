# Changelog

Todas as mudanças relevantes do projeto ficam registradas aqui.

O formato segue o [Keep a Changelog](https://keepachangelog.com/pt-BR/1.1.0/)
e o projeto usa [Versionamento Semântico](https://semver.org/lang/pt-BR/).

## [Não lançado]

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
