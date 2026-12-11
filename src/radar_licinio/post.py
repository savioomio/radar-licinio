"""Texto do post (legenda) a partir de um ``Gasto``.

Regras editoriais (ver ADR 0006 e CONTRIBUTING):

- Só fatos que vieram da fonte, com o link dela.
- Tom neutro: verbo da fase, valor, fornecedor, objeto, data. Sem adjetivo.
- O verbo segue a fase real: contratação não é "gasto", empenho não é
  "pagamento". Dizer que foi pago o que só foi contratado seria erro de fato.
- CPF de pessoa física sai mascarado.
"""

from __future__ import annotations

from dataclasses import dataclass

from radar_licinio.formatar import brl, data_curta, documento
from radar_licinio.modelo import Fase, Gasto

MUNICIPIO = "Licínio de Almeida"

# Nome de exibição dos órgãos conhecidos (a fonte traz a razão social sem acento).
NOMES_ORGAOS = {
    "14108286000138": f"A Prefeitura de {MUNICIPIO}",
}

ROTULO_FASE = {
    Fase.CONTRATACAO: "Contratação",
    Fase.EMPENHO: "Empenho",
    Fase.LIQUIDACAO: "Liquidação",
    Fase.PAGAMENTO: "Pagamento",
}

VERBO = {
    Fase.CONTRATACAO: "contratou",
    Fase.EMPENHO: "empenhou",
    Fase.LIQUIDACAO: "liquidou",
    Fase.PAGAMENTO: "pagou",
}

ROTULO_DATA = {
    Fase.CONTRATACAO: "Resultado homologado em",
    Fase.EMPENHO: "Empenhado em",
    Fase.LIQUIDACAO: "Liquidado em",
    Fase.PAGAMENTO: "Pago em",
}

RODAPE = (
    f"Publicação automática de dados oficiais sobre gastos públicos de {MUNICIPIO} (BA), "
    "com base na Lei de Acesso à Informação (Lei 12.527/2011) e na Lei da Transparência "
    "(LC 131/2009). Encontrou diferença em relação à fonte? Avise para corrigirmos."
)

HASHTAGS = "#LicínioDeAlmeida #TransparênciaPública #DinheiroPúblico #Bahia"


@dataclass(frozen=True, slots=True)
class Post:
    titulo: str
    frase: str
    legenda: str


def nome_orgao(gasto: Gasto) -> str:
    cnpj = gasto.detalhes.get("orgao_cnpj", "")
    return NOMES_ORGAOS.get(cnpj, f"O órgão {gasto.orgao}")


def frase(gasto: Gasto) -> str:
    """A frase principal, de uma linha, que resume o fato."""
    valor = brl(gasto.valor)
    quem = nome_orgao(gasto)
    forn = gasto.fornecedor_nome
    objeto = gasto.objeto.rstrip(".")
    match gasto.fase:
        case Fase.CONTRATACAO:
            return f"{quem} contratou {forn} por {valor}. Objeto: {objeto}."
        case Fase.EMPENHO:
            return f"{quem} empenhou {valor} para {forn}. Objeto: {objeto}."
        case Fase.LIQUIDACAO:
            return f"{quem} liquidou {valor} devidos a {forn}. Objeto: {objeto}."
        case Fase.PAGAMENTO:
            return f"Foi pago {valor} a {forn}. Objeto: {objeto}."


def montar(gasto: Gasto) -> Post:
    linhas = [
        frase(gasto),
        "",
        f"{ROTULO_DATA[gasto.fase]}: {data_curta(gasto.data)}",
        f"Fornecedor: {gasto.fornecedor_nome} ({documento(gasto.fornecedor_documento)})",
        f"Valor: {brl(gasto.valor)}",
    ]
    modalidade = gasto.detalhes.get("modalidade")
    processo = gasto.detalhes.get("processo")
    if modalidade or processo:
        partes = [p for p in (modalidade, f"processo {processo}" if processo else "") if p]
        linhas.append(f"Modalidade: {', '.join(partes)}")
    linhas += [
        "",
        f"Fonte oficial: {gasto.fonte_nome}",
        gasto.fonte_url,
        "",
        RODAPE,
        "",
        HASHTAGS,
    ]
    titulo = f"{ROTULO_FASE[gasto.fase]} de {brl(gasto.valor)}"
    return Post(titulo=titulo, frase=frase(gasto), legenda="\n".join(linhas))
