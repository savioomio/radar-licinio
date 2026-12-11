# 0005. Regras de conversão do PNCP

- Situação: Aceita
- Data: 2026-12-10

## Contexto

No PNCP o edital é publicado primeiro e o resultado (vencedor e valor) entra
semanas depois, item a item. Uma contratação pode ter vários itens e vários
fornecedores. Postar cedo demais, ou item por item, geraria valores parciais
ou dezenas de posts para uma única compra.

## Decisão

Implementado em `src/radar_licinio/fontes/pncp.py`:

1. **Lista por data de atualização**
   (`/contratacoes/atualizacao`), não de publicação, para pegar o resultado
   que chega depois. Filtro por código IBGE do município; o filtro por CNPJ
   nesse endpoint respondeu HTTP 500 em 10/12/2026.
2. Só órgãos da **esfera municipal** (`esferaId == "M"`): uma escola estadual
   na cidade não é gasto do Município.
3. Todas as modalidades (1 a 14 da tabela de domínio), em janelas de até
   365 dias (limite da API).
4. A contratação só vira gasto quando **nenhum item está "Em andamento"**
   (`situacaoCompraItem == 1`). Até lá, o total ainda pode mudar.
5. Resultado com `dataCancelamento` é ignorado.
6. **Um gasto por par (contratação, fornecedor)**: soma os
   `valorTotalHomologado` dos itens que aquele fornecedor venceu. A data é a
   mais recente `dataResultado` entre esses itens.
7. Identificador estável: `pncp:{numeroControlePNCP}:{CNPJ ou CPF do
   fornecedor}`.
8. O mesmo fornecedor com dois nomes diferentes na mesma contratação é
   tratado como erro da fonte (nada é publicado).

## Consequências

- Uma compra grande com muitos itens vira um post por fornecedor, com o
  total dele.
- Se o órgão registrar um resultado novo depois de a contratação já ter sido
  postada para aquele fornecedor, o valor novo não gera post (o id já é
  conhecido). Correção ou complemento é caso para revisão manual.
