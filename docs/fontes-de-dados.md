# Fontes de dados

Levantamento das fontes oficiais de gastos públicos de Licínio de Almeida (BA),
com o que cada uma oferece, como foi testada e a decisão tomada. Fatos de
plataforma mudam: cada item traz a data em que foi verificado. Ao revalidar,
atualize a data e o resultado.

Identificadores do município:

| Dado | Valor | Onde foi conferido |
|---|---|---|
| Código IBGE | `2919405` | resposta da API do PNCP (`unidadeOrgao.codigoIbge`) e Querido Diário |
| CNPJ do Município | `14.108.286/0001-38` | resposta da API do PNCP (`orgaoEntidade.cnpj`) |
| Razão social na fonte | `MUNICIPIO DE LICINIO DE ALMEIDA` | idem |

## Resumo

| Fonte | Tem empenho / pagamento por fornecedor? | Acesso automatizado | Situação no projeto |
|---|---|---|---|
| [PNCP](#pncp) | Não. Tem o **resultado homologado** das contratações | API aberta, sem chave | **Em uso** (fase `contratacao`) |
| [Portal da Prefeitura](#portal-da-transparência-da-prefeitura) | Sim (esperado) | Barreira anti-robô em JavaScript | Em estudo: [#5](https://github.com/savioomio/radar-licinio/issues/5), [#8](https://github.com/savioomio/radar-licinio/issues/8), pedido pela LAI em [#6](https://github.com/savioomio/radar-licinio/issues/6) |
| [TCM-BA, consulta de despesas](#tcm-ba) | Sim (empenho, liquidação, pagamento) | reCAPTCHA v3 | Não usado para coleta; serve para conferência manual |
| [Câmara Municipal](#câmara-municipal) | Só da Câmara | Mesma barreira do portal | Fora do MVP |
| [Diário Oficial do município](#diário-oficial) | Atos, extratos de contrato | Não localizado em formato aberto | Fora do MVP |
| [Querido Diário](#querido-diário) | Diários oficiais indexados | API aberta | Município **não coberto** |
| [SICONFI / Tesouro](#siconfi) | Não. Só agregados contábeis | API aberta, sem chave | Fora do MVP |
| [Portal da Transparência federal](#portal-da-transparência-federal) | Não. Repasses da União ao município | API com chave | Fora do MVP |

---

## PNCP

Portal Nacional de Contratações Públicas, criado pela Lei 14.133/2021. Todo
órgão público é obrigado a publicar nele as contratações.

- Documentação: <https://pncp.gov.br/api/consulta/swagger-ui/index.html> e o
  Manual de Integração do PNCP (tabelas de domínio, como modalidade).
- Acesso: HTTPS, JSON, sem autenticação.
- Limite: o servidor responde **HTTP 429** a rajadas de requisições, sem
  cabeçalho `Retry-After`. O cliente espaça as chamadas em 1,5 s e, ao
  receber 429, espera 30 s, 60 s, 120 s... (ver `src/radar_licinio/http.py`).
- Janela máxima por consulta: **365 dias** (a API responde 422 "Período
  inicial e final maior que 365 dias").

### Endpoints usados

| Uso | Endpoint |
|---|---|
| Contratações **atualizadas** no período, por município | `GET /api/consulta/v1/contratacoes/atualizacao?dataInicial=AAAAMMDD&dataFinal=AAAAMMDD&codigoModalidadeContratacao=N&codigoMunicipioIbge=2919405&pagina=P&tamanhoPagina=50` |
| Uma contratação (para conferência) | `GET /api/consulta/v1/orgaos/{cnpj}/compras/{ano}/{sequencial}` |
| Itens da contratação | `GET /api/pncp/v1/orgaos/{cnpj}/compras/{ano}/{sequencial}/itens?pagina=P&tamanhoPagina=50` |
| Resultado (vencedor) de um item | `GET /api/pncp/v1/orgaos/{cnpj}/compras/{ano}/{sequencial}/itens/{numeroItem}/resultados` |
| Página pública da contratação (link do post) | `https://pncp.gov.br/app/editais/{cnpj}/{ano}/{sequencial}` |

### Validação (10/12/2026)

- `contratacoes/publicacao` filtrado por `codigoMunicipioIbge=2919405`
  devolveu contratações do `MUNICIPIO DE LICINIO DE ALMEIDA`, CNPJ
  `14108286000138`.
- `contratacoes/atualizacao` com o parâmetro `cnpj` respondeu **HTTP 500**;
  com `codigoMunicipioIbge` funciona. Por isso o projeto filtra por município
  e descarta, no código, órgãos que não são da esfera municipal
  (`orgaoEntidade.esferaId != "M"`).
- `contratos` com `cnpjOrgao=14108286000138` respondeu **204 (vazio)** para
  2024, 2025 e 2026: o Município **não publica contratos** no PNCP, só as
  contratações e, em alguns casos, os resultados.
- Volume encontrado: 2024 teve 11 contratações (4 concorrências, 6 pregões, 1
  dispensa); 2025 teve 13 pregões; 2026 (até 10/12) teve 12 (5 concorrências,
  7 pregões).
- Em 2026, só **2** contratações tinham resultado com fornecedor e valor
  (duas concorrências eletrônicas, homologadas em junho, de R$ 718.601,00 e
  R$ 974.460,84). Os pregões aparecem com todos os itens "Em andamento",
  sem resultado: o resultado deles não é enviado ao PNCP.
- Os valores conferem entre `valorTotalHomologado` da contratação e a soma
  dos `valorTotalHomologado` dos resultados.
- Execução real do radar (10/12/2026, janela de 01/01/2024 a 10/12/2026):
  37 contratações atualizadas no período, **3 gastos** gerados, 0
  divergentes. Um pregão eletrônico de 2025 (R$ 585.992,00, resultado em
  26/02/2025) e as duas concorrências de 2026. Os três valores conferem com o
  `valorTotalHomologado` que a própria API devolve para cada contratação.
  Com o intervalo de 1,5 s entre chamadas, o PNCP ainda respondeu 429 algumas
  vezes; a execução completa levou cerca de 5 minutos.

### Limitações

- **Não é gasto executado.** Homologação é o compromisso de contratar. O post
  diz "contratou", nunca "gastou" ou "pagou" (ADR 0006).
- Cobertura baixa: depende de o Município registrar o resultado, o que hoje
  só acontece em parte das concorrências.

### Regras de conversão

Em [ADR 0005](adr/0005-regras-de-conversao-do-pncp.md).

---

## Portal da transparência da Prefeitura

- Endereços: `https://liciniodealmeida.ba.gov.br/` e
  `https://transparencia.liciniodealmeida.ba.gov.br/`.
- DNS (10/12/2026): os dois, e também `camaraliciniodealmeida.ba.gov.br`,
  apontam para o mesmo IP (`45.179.90.148`), com servidores de nome
  `ns1/ns2.procede.org`. Servidor HTTP `openresty`.
- Resposta a um cliente HTTP simples (10/12/2026): **HTTP 200 com uma página
  de verificação** ("One moment, please... Please wait while your request is
  being verified...") que roda um JavaScript ofuscado e recarrega a página. O
  conteúdo real só aparece num navegador que execute esse script.
- O sistema por trás do portal (fornecedor, se há API, CSV ou JSON) ainda
  **não foi identificado**, porque exige passar pela verificação. Isso é o
  objeto da [#5](https://github.com/savioomio/radar-licinio/issues/5).
- Pista (11/12/2026): o e-SIC do portal (`/esic/nova/`) busca dados na API
  `https://apipref.procede.api.br/` (IP `45.179.91.159`, `openresty`), do
  mesmo fornecedor dos servidores de nome (`procede`). Essa API também
  responde com a verificação anti-robô, e sem cabeçalho CORS, o que deixa o
  próprio formulário do e-SIC inutilizável. É provável que as páginas de
  despesa usem a mesma API, que é o primeiro lugar a investigar na #5.

### Base legal para acesso automatizado

A Lei de Acesso à Informação (Lei 12.527/2011), art. 8º, §3º, exige que os
sítios oficiais:

- II: possibilitem a gravação de relatórios em diversos formatos eletrônicos,
  inclusive abertos e não proprietários, como planilhas e texto;
- III: possibilitem o **acesso automatizado por sistemas externos** em
  formatos abertos, estruturados e legíveis por máquina.

A LC 131/2009 (Lei da Transparência) exige a liberação em tempo real das
informações sobre a execução orçamentária e financeira, incluindo, na
despesa, os atos praticados no decorrer da execução (fornecedor, valor,
objeto, número do processo).

### Plano

1. Pedido formal pela LAI de acesso automatizado ou dos dados abertos
   ([#6](https://github.com/savioomio/radar-licinio/issues/6), texto em
   [`pedido-lai.md`](pedido-lai.md)). **Enviado por e-mail em 11/12/2026**
   (o e-SIC não funcionava); prazo de resposta até 31/12/2026, prorrogável
   por 10 dias.
2. Leitura do portal com navegador automático, só leitura, sem login, com
   consultas espaçadas ([#5](https://github.com/savioomio/radar-licinio/issues/5)).
   O motor sem tela [Obscura](https://github.com/h4ckf0r0day/obscura) será
   comparado ao Chromium do Playwright
   ([#8](https://github.com/savioomio/radar-licinio/issues/8)).

---

## TCM-BA

Tribunal de Contas dos Municípios do Estado da Bahia. Recebe dos municípios,
pelo sistema SIGA, os dados da execução da despesa.

- Página: <https://www.tcm.ba.gov.br/consulta-de-despesas/> (Controle Social →
  Consulta de Despesas).
- O formulário (10/12/2026) permite escolher ano ou período, **fase da despesa
  (E = empenho, L = liquidação, P = pagamento)**, município, entidade, órgão,
  unidade orçamentária, elemento de despesa, fonte de recurso e favorecido. É
  a fonte mais completa para o que o projeto quer.
- O envio é protegido por **Google reCAPTCHA v3**
  (`grecaptcha.execute(..., {action: 'validate_captcha'})`). Automatizar o
  envio seria contornar uma proteção contra robôs, o que o projeto não faz.
- Não há API nem download em formato aberto documentado. O projeto
  [georgevbsantiago/tcmbadespesas](https://github.com/georgevbsantiago/tcmbadespesas)
  (última atualização em 2019) coletava essa consulta por GET simples,
  antes de existir o captcha.
- Os dados são declaratórios: o que o município não envia ao SIGA não aparece.

**Uso no projeto:** conferência manual de casos específicos. Uma eventual
abertura dos dados pelo TCM-BA (API ou download) seria a melhor fonte
possível e deve ser reavaliada periodicamente.

---

## Câmara Municipal

`https://camaraliciniodealmeida.ba.gov.br/`: mesmo servidor e mesma
verificação anti-robô do portal da Prefeitura (10/12/2026). Os gastos da
Câmara são da Câmara; ficam fora do MVP.

## Diário Oficial

Há edições numeradas do Diário Oficial do Município (por exemplo, edições
3316 e 3334, de 2026, com editais de concurso, reproduzidas por terceiros),
mas não foi encontrado um endereço oficial com busca ou dados abertos. O
domínio `liciniodealmeida.ba.io.org.br`, padrão de outro fornecedor de
diários, não respondeu (tempo esgotado em 10/12/2026).

## Querido Diário

API da Open Knowledge Brasil que indexa diários oficiais municipais
(`https://api.queridodiario.org.br`). Em 10/12/2026, `GET /cities?city_name=Licínio`
devolveu `territory_id 2919405` com `level "0"` e `availability_date` vazio:
**o município não é coberto**.

## SICONFI

API de dados contábeis do Tesouro Nacional, aberta e sem chave
(`https://apidatalake.tesouro.gov.br/ords/siconfi/tt/`). Em 10/12/2026,
`/rreo?an_exercicio=2026&nr_periodo=4&co_tipo_demonstrativo=RREO&no_anexo=RREO-Anexo 01&id_ente=2919405`
devolveu 295 linhas do Relatório Resumido da Execução Orçamentária da
`Prefeitura Municipal de Licínio de Almeida - BA` (receita prevista para 2026:
R$ 129.074.000,00). São **totais por categoria**, sem fornecedor: servem para
contexto (por exemplo, "quanto já foi gasto com saúde no ano"), não para o
post de cada gasto.

## Portal da Transparência federal

API da CGU (`https://api.portaldatransparencia.gov.br/api-de-dados/`). Exige
chave pessoal (sem ela, HTTP 401 em 10/12/2026). Mostra **repasses da União**
ao município (transferências, convênios), não o gasto feito pela Prefeitura.
Fora do MVP; pode entrar depois para posts sobre dinheiro federal recebido.
