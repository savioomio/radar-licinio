# 0007. Conferência e aprovação antes de publicar

- Situação: Aceita
- Data: 2026-12-10

## Contexto

Errar valor ou fornecedor é o defeito mais grave do projeto. Publicar é uma
ação para fora, difícil de desfazer: print e compartilhamento ficam.

## Decisão

1. **Validação básica** de cada gasto: valor positivo, data entre 2000 e
   hoje, link da fonte em HTTPS.
2. **Conferência na fonte**: imediatamente antes de gerar o post, a fonte é
   consultada de novo só para aquele gasto (`Fonte.conferir`) e fornecedor,
   documento, valor, objeto e data têm de ser idênticos. Divergiu ou sumiu:
   não gera, não registra, tenta de novo na próxima execução e deixa aviso
   no log.
3. **Publicação em dois estágios**:
   - hoje, o destino é só a **pasta local** (`post.png`, `legenda.txt`,
     `gasto.json`), para revisão humana;
   - a publicação no Instagram (issue #7) só será ligada depois de o formato
     ser aprovado, e a primeira publicação real é feita com aprovação
     explícita. O modo automático é uma configuração que se liga de
     propósito, nunca o padrão.

## Consequências

- Dobra o número de chamadas à fonte para cada gasto novo (aceitável: são
  poucos por dia).
- Um gasto alterado na fonte entre a busca e a conferência não sai errado:
  sai na execução seguinte, com o valor novo.
