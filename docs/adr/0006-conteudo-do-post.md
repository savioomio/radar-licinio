# 0006. Conteúdo do post: só fato, verbo da fase, tom neutro

- Situação: Aceita
- Data: 2026-12-10

## Contexto

O perfil publica sobre dinheiro público e pessoas e empresas reais. Um valor
errado, um verbo errado ("pagou" quando só contratou) ou um adjetivo podem
virar acusação injusta, dano a terceiros e perda de credibilidade.

## Decisão

Implementado em `src/radar_licinio/post.py` e `imagem.py`:

- **Só fatos da fonte**: órgão, verbo da fase, valor, fornecedor (com
  CNPJ), objeto, data, modalidade e processo, e o link oficial.
- **O verbo segue a fase**: contratação → "contratou"; empenho →
  "empenhou"; liquidação → "liquidou"; pagamento → "Foi pago". Um teste
  garante que um post de contratação não contém "pago" nem "gast…".
- **Tom neutro**: sem adjetivo, sem comparação, sem insinuação. Um teste
  barra palavras de juízo ("absurdo", "suspeito", "superfaturado"...).
- **Pessoa física**: CPF mascarado (`***.456.789-**`), como no Portal da
  Transparência federal.
- O objeto vem como está na fonte (só os espaços são normalizados). Na imagem
  é cortado com reticências se não couber; a legenda traz o texto inteiro.
- Rodapé fixo explica que é publicação automática de dados oficiais, cita a
  Lei 12.527/2011 e a LC 131/2009 e convida a apontar diferença em relação à
  fonte.
- Imagem 1080 × 1350 (4:5, feed do Instagram), layout fixo e sóbrio.

## Consequências

- Alertas de "preço triplicado" ou "empresa aberta na semana anterior"
  (ideia para depois) exigirão ADR próprio: são comparações, e precisam de
  método e fonte para cada número.
