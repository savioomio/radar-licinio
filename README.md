# Radar Licínio

[![CI](https://github.com/savioomio/radar-licinio/actions/workflows/ci.yml/badge.svg)](https://github.com/savioomio/radar-licinio/actions/workflows/ci.yml)
[![Licença: MIT](https://img.shields.io/badge/licen%C3%A7a-MIT-green.svg)](LICENSE)

Agente que acompanha os gastos públicos de **Licínio de Almeida (BA)** em
fontes oficiais e transforma cada gasto novo num post curto, neutro e com
link para a fonte, pronto para o Instagram.

> A Prefeitura de Licínio de Almeida contratou CONSTRUTORA EXEMPLO LTDA por
> R$ 974.460,84. Objeto: Pavimentação em paralelepípedo de ruas da sede.
>
> Resultado homologado em: 30/06/2026 · Fonte oficial: PNCP

*(exemplo com fornecedor fictício)*

## Por que existe

A Lei Complementar 131/2009 (Lei da Transparência) obriga os municípios a
publicar em tempo real cada gasto, e a Lei de Acesso à Informação
(Lei 12.527/2011) obriga que esses dados sejam acessíveis, inclusive por
sistemas automatizados. Na prática, o dado existe mas fica escondido em
portais difíceis de consultar. O Radar leva o fato até onde as pessoas da
cidade já estão, sem opinião: só o que a fonte oficial diz, com o link para
conferir.

Inspirações: projetos de transparência que publicam automaticamente os gastos
de câmaras e prefeituras a partir dos dados oficiais.

## O que faz hoje

1. Busca no **PNCP** (Portal Nacional de Contratações Públicas) as
   contratações dos órgãos municipais que já têm resultado homologado.
2. Busca os **empenhos** do dia no portal da transparência da Solar
   Informática (o sistema que o portal da Prefeitura usa para a despesa).
   Pessoa física não vira post: fica só para totais, sem nome nem CPF
   ([ADR 0010](docs/adr/0010-fonte-solar-e-pessoa-fisica.md)).
3. **Confere** cada gasto novo consultando a fonte de novo antes de usar.
4. Gera o post numa pasta local: imagem 1080 × 1350 (`post.png`), legenda
   completa (`legenda.txt`) e os dados exatos (`gasto.json`).
5. Roda sozinho a cada login do Mac e todo dia às 08:00 (launchd), sem
   repetir gasto já gerado.

Ainda **não publica** no Instagram: os posts ficam na pasta para revisão.

## Fontes de dados

| Fonte | O que dá | Situação |
|---|---|---|
| [PNCP](https://pncp.gov.br) | Contratações com fornecedor vencedor, valor homologado e objeto | **Em uso** |
| [Portal da transparência (Solar Informática)](https://portaldatransparencia.solarinfo.com.br/webrun5/) | Empenhos (diário), liquidações e pagamentos (mensal) | **Em uso** para empenhos; liquidação e pagamento depois |
| Portal da transparência da Prefeitura | Índice de links para o sistema da Solar | Verificação anti-robô; pedido pela LAI em [#6](https://github.com/savioomio/radar-licinio/issues/6) |
| [TCM-BA](https://www.tcm.ba.gov.br/consulta-de-despesas/) | Empenhos, liquidações e pagamentos | Só conferência manual (reCAPTCHA) |
| SICONFI, Portal da Transparência federal, Querido Diário | Agregados, repasses federais, diários | Avaliados; fora do MVP |

Detalhes, endpoints, testes feitos e datas de validação em
[`docs/fontes-de-dados.md`](docs/fontes-de-dados.md).

## Instalação

Requisitos: macOS, [uv](https://docs.astral.sh/uv/) (`brew install uv`). O uv
instala o Python certo (3.12+).

```bash
git clone https://github.com/savioomio/radar-licinio.git
cd radar-licinio
uv sync
```

## Como rodar

```bash
uv run radar-licinio rodar --seco -v          # mostra o que faria, sem gravar
uv run radar-licinio rodar                    # gera os posts novos
uv run radar-licinio rodar --desde 2026-01-01 # escolhe a janela
uv run radar-licinio estado                   # resumo do que já foi gerado
```

Os posts vão para `~/Documents/radar-licinio/posts/`. Para rodar sozinho ao
ligar o Mac:

```bash
scripts/instalar.sh      # liga o agente do launchd
scripts/desinstalar.sh   # desliga (mantém dados e posts)
```

Configuração por variáveis de ambiente, todas opcionais, listadas em
[`.env.example`](.env.example). Operação do dia a dia, logs e correção de
post em [`docs/operacao.md`](docs/operacao.md).

## Como funciona

Fontes plugáveis entregam `Gasto`s; o ciclo valida, confere na fonte, gera o
post e registra num SQLite local para nunca repetir. Diagrama e módulos em
[`docs/arquitetura.md`](docs/arquitetura.md). Decisões, com o porquê de cada
uma, em [`docs/adr/`](docs/adr).

## Princípios

- **Só fato com fonte oficial e link.** Nada de adjetivo, opinião ou
  insinuação.
- **O verbo segue a fase**: contratação é "contratou", não "gastou" nem
  "pagou".
- **Exatidão acima de tudo**: valores em `Decimal`, conferência na fonte antes
  de gerar o post, e nada é publicado sem aprovação do formato.
- **Respeito à fonte**: consultas espaçadas, sem contornar captcha.
- **Privacidade**: gasto com pessoa física não vira post nem guarda nome ou
  CPF; CPF nunca é exibido inteiro; nenhum segredo no
  repositório.

## Limitações

- O Município registra no PNCP o resultado de poucas licitações (2 em 2026
  até dezembro); o grosso dos posts vem dos empenhos.
- Liquidações e pagamentos ainda não viram post (o portal os atualiza por
  mês).
- A fonte da Solar depende de nomes internos do sistema Webrun; se o portal
  mudar, ela falha com erro claro e não gera nada.
- Um resultado registrado no PNCP depois de a contratação já ter sido postada
  para o mesmo fornecedor não gera post novo (ver
  [ADR 0005](docs/adr/0005-regras-de-conversao-do-pncp.md)).
- O agendamento é para macOS (launchd).
- A publicação no Instagram ainda não existe ([#7](https://github.com/savioomio/radar-licinio/issues/7)).

## Outro município

O código do município está em `RADAR_IBGE` e o nome de exibição do órgão em
`post.py` (`NOMES_ORGAOS`, `MUNICIPIO`). Para outra cidade, faça um fork,
troque esses valores e revise as fontes em `docs/fontes-de-dados.md`, porque
cada portal municipal é diferente.

## Contribuir

Leia o [guia de contribuição](CONTRIBUTING.md). Achou um post com dado
diferente da fonte? Abra uma issue com o modelo **Correção de dado
publicado**: é a prioridade máxima. Vulnerabilidades: veja a
[política de segurança](SECURITY.md).

Este projeto segue um [código de conduta](CODE_OF_CONDUCT.md).

## Licença

[MIT](LICENSE). O porquê da escolha está no
[ADR 0002](docs/adr/0002-licenca-mit.md).
