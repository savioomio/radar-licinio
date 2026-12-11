# CLAUDE.md: Radar Licínio

Contexto para assistentes de IA (e pessoas) que trabalham neste repositório.
Tudo em português. Repositório **público**: escreva de forma impessoal, sem
nome de pessoa, sem dado pessoal e sem segredo em código, docs, commits ou
issues.

## O que é

Agente local (macOS, launchd) que busca os gastos públicos de Licínio de
Almeida (BA) em fontes oficiais, confere cada gasto novo na fonte e gera um
post neutro com link da fonte (imagem + legenda) numa pasta local. Publicação
no Instagram ainda não existe (issue #7).

## Comece por aqui

```bash
cat README.md
cat docs/fontes-de-dados.md     # o que cada fonte dá e como foi validada
cat docs/arquitetura.md
ls docs/adr/                    # decisões, com o porquê
gh issue list                   # o que está em aberto
uv sync && uv run pytest
```

## Estado atual (2026-12-11, v0.1.0 + fonte Solar na main)

- Fontes em uso:
  - **PNCP** (contratações homologadas). Cobertura baixa: o Município
    registra poucos resultados.
  - **Solar Informática** (`portaldatransparencia.solarinfo.com.br/webrun5`,
    Webrun), fase `empenho`, por HTTP simples, sem navegador (ADR 0010).
    Sem barreira anti-robô; exportação JSON da grade por mês e conferência
    no detalhe público de cada empenho (traz CNPJ/CPF, processo, contrato).
    Primeira execução real (04 a 11/12/2026): 66 empenhos, 41 posts, 25 de
    pessoa física sem post, 0 divergências. Liquidações e pagamentos
    (atualização mensal) ainda não viram post.
- Pessoa física (CPF): sem post, sem nome e sem CPF guardados; só valor,
  data, órgão e natureza para totais futuros. MEI tem CNPJ e hoje entra como
  empresa (decisão em aberto na #14).
- O conteúdo dos posts foi aprovado; **marca própria, design dos posts e
  conta do Instagram** ficaram para a próxima sessão (#14). O visual de
  `imagem.py` é provisório.
- Comparação Chromium × Obscura: #8 (relacionada a savioomio/ancap#164);
  menos necessária, já que a Solar não exige navegador.
- Pedido pela LAI de acesso automatizado: **enviado por e-mail em
  11/12/2026** (o formulário do e-SIC não funciona: a API
  `apipref.procede.api.br` responde com a verificação anti-robô e sem CORS).
  Prazo até 31/12/2026, prorrogável por 10 dias. Sem protocolo ainda.
  Andamento na #6.
- Instagram: conta nova a ser criada manualmente; depois, conta profissional
  e API oficial da Meta (#7). Até lá, só pasta local. Nada foi publicado.
- TCM-BA: reCAPTCHA. Não automatizar; uso só para conferência manual.
- O agente do launchd roda o código da cópia local do repositório
  (`uv run --project`): com a `main` atualizada, a coleta diária já inclui
  a Solar; o estado da v0.1 migra sozinho.

## Regras que não se quebram

1. **Exatidão**: valor sempre `Decimal`; conferir na fonte antes de gerar
   (`Fonte.conferir`); errar valor ou fornecedor é o pior defeito.
2. **Texto**: só fato da fonte, com link; verbo da fase (contratação não é
   "gastou"/"pagou"); sem adjetivo ou juízo; CPF mascarado. ADR 0006.
3. **Publicar é ação para fora**: a primeira publicação real só com ordem
   explícita; o modo automático só depois de o formato ser aprovado. ADR 0007.
4. **Não contornar captcha** (TCM-BA). Fontes com navegador: só leitura,
   sem login, uma consulta por vez, com intervalo. Fechar o navegador ao
   terminar.
5. **Segredos** só em variável de ambiente ou Keychain do macOS
   (`security add-generic-password -s radar-licinio ...`); `.env.example`
   lista os nomes.
6. Navegador automático em página pública: começar o comando com
   `SEM_LOGIN=1` (exigência do ambiente local) e fechar ao terminar.

## Fluxo de trabalho

- `main` protegida: só por PR, CI verde ("lint e testes"), histórico linear
  (merge por rebase), sem force push.
- Branch por mudança (`feat/`, `fix/`, `docs/`, `build/`, `ci/`, `test/`),
  commits pequenos em Conventional Commits, em português.
- Verificação local: `uv run ruff check . && uv run ruff format --check . && uv run mypy && uv run pytest`.
- Commits com o e-mail noreply do GitHub (configurado no repositório local).
- Versão: SemVer, tag `vX.Y.Z` + release no GitHub + `CHANGELOG.md`
  (versão em `pyproject.toml` e `src/radar_licinio/__init__.py`).

## Licença

MIT (ADR 0002): o objetivo é que qualquer município, jornal local ou
associação copie o radar com o mínimo de atrito; os dados já são públicos.
AGPL/GPL foram descartadas por criarem dúvida jurídica para órgãos e
pequenas organizações que queiram adaptar o código.

## Documentação sempre em dia

Ao terminar qualquer trabalho: atualizar este arquivo (estado atual),
`README.md`, `docs/` correspondente, `CHANGELOG.md` (seção *Não lançado*) e,
se houve decisão, um ADR novo. Fato de fonte de dados vai com a data da
verificação.

## Vídeo (futuro)

Quando houver vídeo para gastos de interesse, as ferramentas e técnicas vêm
do projeto de produção de vídeo local (`~/Claude/produtor-de-video`, ler o
CLAUDE.md de lá). O vídeo é feito neste repositório; o que for aprendido volta
para lá.
