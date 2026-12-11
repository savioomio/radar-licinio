# Registros de decisão de arquitetura (ADR)

Cada decisão relevante do projeto fica num arquivo curto, numerado, que não
se reescreve: decisão nova que muda outra ganha arquivo novo, e a antiga
passa a "Substituída por ADR NNNN". Formato de
[Michael Nygard](https://cognitect.com/blog/2011/11/15/documenting-architecture-decisions).

| Nº | Título | Situação |
|---|---|---|
| [0001](0001-registrar-decisoes-em-adr.md) | Registrar decisões em ADR | Aceita |
| [0002](0002-licenca-mit.md) | Licença MIT | Aceita |
| [0003](0003-python-uv-biblioteca-padrao.md) | Python com uv e o mínimo de dependências | Aceita |
| [0004](0004-fontes-de-dados.md) | Fontes de dados: PNCP agora, portal da Prefeitura depois | Aceita, complementada pelo 0010 |
| [0005](0005-regras-de-conversao-do-pncp.md) | Regras de conversão do PNCP | Aceita |
| [0006](0006-conteudo-do-post.md) | Conteúdo do post: só fato, verbo da fase, tom neutro | Aceita |
| [0007](0007-conferencia-e-aprovacao-antes-de-publicar.md) | Conferência e aprovação antes de publicar | Aceita |
| [0008](0008-agendamento-com-launchd.md) | Agendamento com launchd | Aceita |
| [0009](0009-estado-local-em-sqlite.md) | Estado local em SQLite, fora do repositório | Aceita |
| [0010](0010-fonte-solar-e-pessoa-fisica.md) | Empenhos pelo portal da Solar e regra de pessoa física | Aceita |

Modelo para um novo ADR:

```markdown
# NNNN. Título

- Situação: Proposta | Aceita | Substituída por ADR NNNN
- Data: AAAA-MM-DD

## Contexto
## Decisão
## Consequências
```
