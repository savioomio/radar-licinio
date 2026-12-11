# Arquitetura

## Visão geral

```
            launchd (login e 08:00)
                     │
                     ▼
        radar-licinio rodar  (cli.py)
                     │
                     ▼
   ┌──────────── rodar.executar ─────────────┐
   │ 1. janela por fonte: última ok − 7 dias  │
   │ 2. fonte.buscar(desde, até)              │──► Fonte (fontes/)
   │ 3. para cada gasto novo:                 │      ├─ PNCP (pncp.py)         em uso
   │    a. validação básica                   │      └─ Solar (solar.py)       em uso
   │    b. fonte.conferir(gasto)  ◄─ de novo  │
   │       pessoa física → só registra total  │
   │    c. publicar.local.gerar → pasta       │──► post.png, legenda.txt, gasto.json
   │    d. estado.registrar_gerado            │──► estado.sqlite
   └──────────────────────────────────────────┘
                     │
                     ▼
         (futuro) publicar.instagram (#7)
```

## Módulos

| Módulo | Papel |
|---|---|
| `modelo.py` | `Gasto` (imutável, `valor` sempre `Decimal`) e `Fase` (contratação, empenho, liquidação, pagamento). É a única coisa que as partes compartilham. |
| `fontes/base.py` | Contrato `Fonte`: `buscar(desde, até)` e `conferir(gasto)`. |
| `fontes/pncp.py` | Fonte PNCP. Regras em [ADR 0005](adr/0005-regras-de-conversao-do-pncp.md). |
| `fontes/solar.py` | Fonte de empenhos do portal da Solar (Webrun): exportação JSON mensal da grade e conferência no detalhe público de cada empenho. Regras em [ADR 0010](adr/0010-fonte-solar-e-pessoa-fisica.md). |
| `http.py` | Requisições e GET de JSON só com a biblioteca padrão: HTTPS obrigatório, intervalo mínimo entre chamadas, nova tentativa em 429/5xx/rede, `Decimal` na leitura. |
| `rodar.py` | O ciclo: janela, busca, validação, conferência, geração, registro. |
| `post.py` | Legenda e frase principal. Regras editoriais em [ADR 0006](adr/0006-conteudo-do-post.md). |
| `imagem.py` | Imagem 1080 × 1350 com Pillow. |
| `publicar/local.py` | Grava a pasta do post para revisão. |
| `estado.py` | SQLite: o que já foi gerado e publicado, e as execuções. |
| `formatar.py` | Moeda, datas e documento (CNPJ inteiro, CPF mascarado). |
| `config.py` | Variáveis de ambiente (`.env.example`). |
| `cli.py` | `radar-licinio rodar` e `radar-licinio estado`; log em arquivo com rotação. |

## Garantias e onde estão

| Garantia | Onde | Teste |
|---|---|---|
| Nenhum centavo passa por `float` | `http.py` (`parse_float=Decimal`), `Gasto.__post_init__`, `formatar.brl` | `test_formatar.py`, `test_http.py`, `test_post.py` |
| Nunca repetir gasto | `estado.conhecido`, id estável por fonte | `test_rodar.py::test_gera_post_e_nao_repete` |
| Conferir antes de gerar | `rodar.executar` + `Fonte.conferir` | `test_rodar.py::test_divergencia_*` |
| Verbo da fase certo e tom neutro | `post.frase` | `test_post.py` |
| CPF nunca inteiro | `formatar.documento` | `test_post.py::test_cpf_*` |
| Falha da fonte não avança a janela | `estado.concluir_execucao(erro=…)` | `test_rodar.py::test_erro_da_fonte_*` |
| Não sobrecarregar a fonte | `http.INTERVALO_MINIMO`, espera de 30 s no 429 | `test_http.py` |

## Adicionar uma fonte

1. Criar `fontes/<nome>.py` com uma classe que tenha `nome`, `buscar` e
   `conferir`, devolvendo `Gasto` com `id` prefixado pelo nome da fonte
   (`portal:…`).
2. Documentar em `docs/fontes-de-dados.md` (endpoints, validação com data,
   limitações) e registrar a decisão num ADR.
3. Testes com respostas sintéticas no formato real (ver `tests/conftest.py`).
4. Ligar a fonte em `cli.py`.
