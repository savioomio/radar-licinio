# 0010. Empenhos pelo portal da Solar e regra de pessoa física

- Situação: Aceita
- Data: 2026-12-11
- Complementa: ADR 0004 (a parte "portal da Prefeitura com navegador" deixa
  de ser necessária)

## Contexto

O teste de 11/12/2026 (ver `docs/fontes-de-dados.md`) mostrou que:

- os empenhos, liquidações e pagamentos não estão no portal da Prefeitura,
  e sim no portal da transparência da **Solar Informática** (Webrun),
  linkado por ele;
- esse portal **não tem** a verificação anti-robô e oferece, a qualquer
  cidadão, exportação em CSV, JSON, XML e outros formatos;
- a exportação JSON da grade de empenhos traz data, órgão, número, natureza,
  favorecido, valor e **histórico** (o objeto do gasto);
- a página pública de detalhe de cada empenho traz, além disso, o **tipo
  de documento** do favorecido (CNPJ ou CPF), o próprio documento, o
  processo licitatório e o contrato;
- a mesma sequência que o navegador faz (abrir a tela, aplicar o filtro de
  período, exportar) funciona com requisições HTTP simples, sem executar
  JavaScript e sem contornar nenhuma proteção;
- boa parte dos favorecidos é **pessoa física**: auxílios financeiros a
  pessoas em tratamento de saúde, diárias de servidores, serviços prestados
  por pessoas.

## Decisão

1. Nova fonte `FontePortalSolar` (`src/radar_licinio/fontes/solar.py`), fase
   `empenho`, **sem navegador**:
   - lista: para cada mês da janela, uma sessão nova; regra de filtro de
     período; exportação JSON da grade;
   - conferência: a página pública de detalhe do empenho (o mesmo link do
     botão "Detalhes"), lida de novo antes de gerar o post;
   - o link do post é o próprio detalhe do empenho;
   - ritmo: o mesmo intervalo mínimo de 1,5 s entre requisições do projeto,
     User-Agent que identifica o projeto, uma consulta por vez.
2. Janela inicial curta (7 dias) para esta fonte: na primeira execução não se
   geram centenas de posts de meses passados.
3. **Pessoa física não vira post individual** (decisão tomada em
   11/12/2026, depois de ver os dados):
   - o tipo vem do detalhe (`DOC = CPF`); não é adivinhado pelo nome;
   - o gasto fica registrado no estado só com valor, data, órgão e natureza,
     **sem nome, sem CPF e sem link**, para entrar em totais agregados no
     futuro (por exemplo, "R$ X em auxílios a pessoas em tratamento de saúde
     fora do município, em dezembro");
   - CPF nunca é guardado nem exibido; um CPF colado ao nome na lista é
     removido.
   - Vale também para o PNCP (resultado com `niFornecedor` de 11 dígitos).
4. Pessoa jurídica: post com nome, CNPJ, número do empenho, natureza,
   processo, contrato e fonte do recurso, e uma frase curta explicando o que
   é empenho.
5. As execuções passam a ser registradas por fonte: uma fonte fora do ar não
   impede a outra nem atrasa a janela dela.

## Consequências

- Os posts do dia a dia passam a vir dos empenhos (dezenas por semana); o
  volume para publicar no Instagram precisará de regra própria quando a
  publicação for ligada (#7).
- A coleta depende de nomes internos da Webrun (regra de filtro, identificador
  da grade). Se o portal mudar, a exportação deixa de ser JSON e a fonte falha
  com erro claro, sem gerar nada.
- Liquidações e pagamentos (atualizados mensalmente) ficam para uma próxima
  etapa, com a mesma técnica.
