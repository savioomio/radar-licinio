## O que muda

<!-- Uma ou duas frases. -->

## Por quê

<!-- Link da issue, se houver: "Resolve #123". -->

## Como testar

```bash
uv run ruff check . && uv run ruff format --check . && uv run mypy && uv run pytest
```

## Checklist

- [ ] Commits no padrão Conventional Commits
- [ ] Testes cobrindo a mudança
- [ ] Texto de post: só fato, fonte com link, tom neutro, CPF mascarado
- [ ] Nenhum segredo nem dado pessoal no diff
- [ ] README, `docs/` e `CHANGELOG.md` (seção *Não lançado*) atualizados
- [ ] Decisão nova registrada em `docs/adr/`
