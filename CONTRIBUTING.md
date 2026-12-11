# Como contribuir

Obrigado pelo interesse. O Radar Licínio publica fatos sobre dinheiro público
com fonte oficial, então o critério número um de qualquer contribuição é
**exatidão**: um valor ou fornecedor errado num post é o pior defeito possível
deste projeto.

## Antes de começar

- Leia o [README](README.md), a [arquitetura](docs/arquitetura.md) e as
  [fontes de dados](docs/fontes-de-dados.md).
- Decisões já tomadas estão em [`docs/adr/`](docs/adr). Para mudar uma delas,
  abra uma issue propondo um novo ADR que substitua o anterior.
- Para mudanças grandes, abra uma issue antes de escrever código.

## Ambiente

Requisitos: macOS ou Linux, [uv](https://docs.astral.sh/uv/) e Python 3.12+
(o `uv` instala o Python certo sozinho).

```bash
git clone https://github.com/savioomio/radar-licinio.git
cd radar-licinio
uv sync
uv run pytest
```

## Fluxo de trabalho

1. Crie uma branch a partir de `main` com prefixo do tipo da mudança:
   `feat/…`, `fix/…`, `docs/…`, `build/…`, `ci/…`, `test/…`, `refactor/…`.
2. Faça commits pequenos, cada um com uma mudança só.
3. Rode a verificação completa antes de abrir o PR:

   ```bash
   uv run ruff check . && uv run ruff format --check . && uv run mypy && uv run pytest
   ```

4. Abra o pull request preenchendo o modelo. A branch `main` é protegida: só
   entra código por PR, com o CI verde e histórico linear (merge por rebase).

## Mensagens de commit

O projeto segue o [Conventional Commits](https://www.conventionalcommits.org/pt-br/v1.0.0/),
em português:

```
feat(pncp): busca os resultados homologados de cada contratação

Corpo opcional explicando o porquê, não o quê.
```

Tipos usados: `feat`, `fix`, `docs`, `test`, `refactor`, `build`, `ci`,
`chore`. Mudança incompatível leva `!` depois do tipo (`feat!: …`) e uma
linha `BREAKING CHANGE:` no corpo.

## Regras do conteúdo dos posts

Qualquer mudança no texto ou na imagem dos posts precisa respeitar:

- **Só fatos com fonte oficial**, sempre com o link da fonte.
- **Tom neutro**: sem adjetivo, sem juízo, sem insinuação. "A Prefeitura
  contratou X por R$ Y para Z" e nada além.
- **Valores em `Decimal`**, nunca `float`.
- **CPF nunca aparece inteiro**: pessoa física fornecedora sai com o CPF
  mascarado (`***.456.789-**`).
- Toda regra de texto nova vem com teste.

## Dados nos testes

Os testes usam respostas **sintéticas** no formato real das APIs
(`tests/fixtures/`). Não grave nos fixtures dados de pessoa física reais.

## Segredos

Nada de chave, token ou senha no repositório, em issue ou em PR. Configuração
sensível vai em variável de ambiente ou no Keychain do macOS; o modelo está em
[`.env.example`](.env.example). Veja a [política de segurança](SECURITY.md).

## Documentação

Mudou comportamento, fonte de dados ou decisão? Atualize no mesmo PR o
`README.md`, o `docs/` correspondente, o `CHANGELOG.md` (seção
*Não lançado*) e, se for decisão, um ADR novo.

## Versões

O projeto usa [Versionamento Semântico](https://semver.org/lang/pt-BR/). Cada
versão vira uma tag `vX.Y.Z` com release no GitHub e entrada no
[CHANGELOG](CHANGELOG.md).

## Código de conduta

Ao participar você concorda com o [Código de Conduta](CODE_OF_CONDUCT.md).
