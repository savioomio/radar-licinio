# Pedido de acesso à informação (modelo)

Modelo do pedido à Prefeitura de Licínio de Almeida para liberar o acesso
automatizado aos dados de despesa ([#6](https://github.com/savioomio/radar-licinio/issues/6)).
Pode ser enviado pelo e-SIC do município ou protocolado na Prefeitura. Os
campos entre colchetes são de quem envia.

Endereços do e-SIC (confirmados em 11/12/2026, num navegador comum: a
verificação anti-robô do portal também vale para eles):

- Página do e-SIC: <https://transparencia.liciniodealmeida.ba.gov.br/esic/>
- Novo pedido: <https://transparencia.liciniodealmeida.ba.gov.br/esic/nova/>

**O formulário não funcionava em 11/12/2026**: as listas de órgão e categoria
vêm da API `apipref.procede.api.br`, que responde com a mesma verificação
anti-robô do portal e sem cabeçalho CORS; o navegador descarta a resposta e
o formulário fica sem opções. Por isso o pedido foi enviado por e-mail para
`administracao@liciniodealmeida.ba.gov.br`, com cópia para
`gabinete@liciniodealmeida.ba.gov.br`. Andamento, datas e prazo na
[#6](https://github.com/savioomio/radar-licinio/issues/6).

Prazos da Lei 12.527/2011 (art. 11): resposta em até 20 dias, prorrogáveis
por mais 10 com justificativa. Negado o pedido, cabe recurso em 10 dias
(art. 15) à autoridade hierarquicamente superior.

---

**Assunto:** Pedido de acesso à informação: dados de despesa em formato aberto e acesso automatizado ao portal da transparência

À Prefeitura Municipal de Licínio de Almeida (BA)

Com base na Lei nº 12.527/2011 (Lei de Acesso à Informação) e na Lei
Complementar nº 131/2009, solicito:

1. **Os dados de execução da despesa** do Município (empenhos, liquidações e
   pagamentos) do exercício de 2026 até a data da resposta, em formato
   aberto e legível por máquina (CSV ou JSON), contendo para cada registro:
   data, número do empenho, fase, valor, nome e CPF/CNPJ do favorecido,
   objeto ou histórico, número do processo licitatório ou de dispensa,
   órgão e unidade orçamentária, elemento de despesa e fonte de recurso.

2. **O endereço e a forma de acesso automatizado** a esses dados no portal da
   transparência, de modo que sistemas externos possam consultá-los de forma
   contínua, como determina o art. 8º, §3º, incisos II e III, da Lei
   nº 12.527/2011 ("possibilitar a gravação de relatórios em diversos
   formatos eletrônicos, inclusive abertos e não proprietários" e
   "possibilitar o acesso automatizado por sistemas externos em formatos
   abertos, estruturados e legíveis por máquina").

Informo que hoje as páginas do portal
(`transparencia.liciniodealmeida.ba.gov.br`) só são exibidas depois de uma
verificação automática contra robôs, o que impede o acesso automatizado
previsto em lei. Caso essa verificação precise ser mantida por segurança,
solicito que seja disponibilizada uma alternativa, como um endereço de
download dos dados em formato aberto ou uma API pública.

Os dados serão usados para divulgação informativa dos gastos públicos do
Município, sempre com a indicação da fonte oficial.

Peço que a resposta seja enviada por meio eletrônico.

[Nome completo]
[CPF, se o canal exigir]
[E-mail para resposta]
[Data]
