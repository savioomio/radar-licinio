# 0009. Estado local em SQLite, fora do repositório

- Situação: Aceita
- Data: 2026-12-10

## Contexto

"Nunca publicar o mesmo gasto duas vezes" precisa sobreviver a reinício,
falha de rede e execução repetida. E o que foi publicado é registro do
projeto, não código.

## Decisão

- Um arquivo SQLite (`estado.sqlite`) na pasta de dados
  (`RADAR_DADOS`, padrão `~/Library/Application Support/radar-licinio`),
  ignorado pelo git.
- Tabela `gastos`: id estável do gasto, fase, fornecedor, valor (texto, sem
  `float`), data, link da fonte, pasta do post, quando foi gerado, e quando,
  onde e em que endereço foi publicado.
- Tabela `execucoes`: janela consultada, início, fim, novos e erro. A
  próxima janela parte da última execução **sem erro**, menos
  `RADAR_SOBREPOSICAO_DIAS` (padrão 7).
- `registrar_publicado` só atualiza um gasto gerado e ainda não publicado:
  a segunda tentativa de marcar o mesmo gasto é erro.

## Consequências

- Apagar o `estado.sqlite` faz o radar regenerar tudo da janela inicial (útil
  para testes, perigoso com publicação automática ligada).
- Cópia de segurança fica a cargo do Time Machine do próprio Mac.
