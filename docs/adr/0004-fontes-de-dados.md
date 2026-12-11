# 0004. Fontes de dados: PNCP agora, portal da Prefeitura depois

- Situação: Aceita (complementada pelo ADR 0010)
- Data: 2026-12-10

## Contexto

O projeto quer publicar cada gasto novo: empenho, liquidação e pagamento,
com fornecedor, valor, objeto e data. O levantamento completo está em
[`docs/fontes-de-dados.md`](../fontes-de-dados.md). Em resumo, em 10/12/2026:

- Portal da Prefeitura: deve ter os dados, mas toda página passa antes por
  uma verificação anti-robô em JavaScript.
- TCM-BA: tem empenho, liquidação e pagamento por município, atrás de
  reCAPTCHA v3.
- PNCP: API oficial aberta, estável e documentada; tem o resultado
  homologado das contratações (fornecedor, valor, objeto), mas não o empenho
  nem o pagamento, e o Município só registra resultado de parte das
  concorrências.
- Querido Diário não cobre o município; SICONFI só tem agregados; o Portal
  da Transparência federal só tem repasses da União.

## Decisão

1. O MVP usa o **PNCP** como única fonte automática, na fase
   `contratacao`.
2. O código é organizado por **fontes plugáveis** (`Fonte` com `buscar` e
   `conferir`), e o resto do sistema só conhece o modelo `Gasto`. A fonte do
   portal da Prefeitura entra depois sem mudar o resto.
3. Em paralelo:
   - pedido formal pela LAI de acesso automatizado ou dados abertos
     (art. 8º, §3º, III da Lei 12.527/2011);
   - leitura do portal da Prefeitura com navegador automático, só leitura,
     sem login, com consultas espaçadas, sem paralelismo e fora de horário de
     pico. O portal é público e a lei exige que aceite acesso automatizado;
     a verificação anti-robô não protege dado sigiloso. Comparação de motores
     (Chromium do Playwright e Obscura) na issue #8.
4. O TCM-BA **não** é coletado automaticamente: o reCAPTCHA é uma proteção
   explícita contra robôs, e não há base para contorná-la. Fica para
   conferência manual.

## Consequências

- Poucos posts no começo (resultados homologados são raros).
- O texto do post precisa dizer a fase certa (ADR 0006): "contratou" não é
  "gastou".
- Quando a fonte do portal existir, os posts de empenho e pagamento passam a
  ser o principal; os de contratação continuam como complemento.
