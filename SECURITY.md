# Política de segurança

## Versões suportadas

Só a versão mais recente (a última tag `vX.Y.Z`) recebe correções.

## Como relatar uma vulnerabilidade

**Não abra issue pública.** Use o canal privado do GitHub: aba
**Security** → **Report a vulnerability** neste repositório. O relato fica
visível só para quem mantém o projeto.

Inclua, se puder: o que encontrou, como reproduzir e o impacto possível. A
resposta inicial vem em até 7 dias.

## O que conta como problema de segurança aqui

- Qualquer forma de vazar segredo (token do Instagram, chave de API) por log,
  arquivo gerado, mensagem de erro ou commit.
- Post gerado com dado pessoal exposto (por exemplo, CPF inteiro).
- Forma de fazer o agente publicar conteúdo que não veio da fonte oficial
  (injeção de texto pela resposta da API, arquivo local adulterado etc.).
- Dependência com vulnerabilidade conhecida que afete o uso do projeto.

## Como o projeto guarda segredos

- Segredos ficam **fora do repositório**: em variável de ambiente ou no
  Keychain do macOS. O arquivo [`.env.example`](.env.example) lista os nomes,
  sem valores.
- `.env`, `segredos/` e as pastas de dados locais estão no `.gitignore`.
- O GitHub está com *secret scanning* e *push protection* ligados.

## Erro de conteúdo não é vulnerabilidade, mas é urgente

Achou um post com valor, fornecedor, data ou objeto diferente da fonte
oficial? Abra uma issue com o modelo **Correção de dado publicado**. Esse é o
defeito mais grave do projeto e tem prioridade sobre qualquer outro trabalho.
