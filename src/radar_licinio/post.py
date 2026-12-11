"""Texto do post (legenda) a partir de um ``Gasto``.

Regras editoriais (ver ADR 0006 e CONTRIBUTING):

- Só fatos que vieram da fonte, com o link dela.
- Tom neutro: verbo da fase, valor, fornecedor, objeto, data. Sem adjetivo.
- O verbo segue a fase real: contratação não é "gasto", empenho não é
  "pagamento". Dizer que foi pago o que só foi contratado seria erro de fato.
- CPF de pessoa física sai mascarado.
"""

from __future__ import annotations

import unicodedata
from dataclasses import dataclass

from radar_licinio.formatar import brl, data_curta, documento
from radar_licinio.modelo import Fase, Gasto

MUNICIPIO = "Licínio de Almeida"

# Nome de exibição dos órgãos conhecidos. As fontes trazem a razão social em
# maiúsculas e às vezes sem acento; a busca é por CNPJ (PNCP) ou pelo nome
# normalizado (portal da Solar).
NOMES_ORGAOS = {
    "14108286000138": f"A Prefeitura de {MUNICIPIO}",
}
NOMES_ORGAOS_POR_NOME = {
    "PREFEITURA MUNICIPAL DE LICINIO DE ALMEIDA": f"A Prefeitura de {MUNICIPIO}",
    "MUNICIPIO DE LICINIO DE ALMEIDA": f"A Prefeitura de {MUNICIPIO}",
    "FUNDO MUNICIPAL DE SAUDE": f"O Fundo Municipal de Saúde de {MUNICIPIO}",
    "FUNDO MUNICIPAL DE EDUCACAO": f"O Fundo Municipal de Educação de {MUNICIPIO}",
    "FUNDO MUNICIPAL DE ASSISTENCIA SOCIAL": (
        f"O Fundo Municipal de Assistência Social de {MUNICIPIO}"
    ),
    "CAMARA MUNICIPAL DE LICINIO DE ALMEIDA": f"A Câmara Municipal de {MUNICIPIO}",
}

EXPLICACAO_FASE = {
    Fase.CONTRATACAO: "",
    Fase.EMPENHO: (
        "Empenho é a reserva do dinheiro no orçamento para pagar uma compra ou um "
        "serviço. O pagamento vem depois, quando a entrega é confirmada."
    ),
    Fase.LIQUIDACAO: "Liquidação é a confirmação de que a compra ou o serviço foi entregue.",
    Fase.PAGAMENTO: "",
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


def _normalizar(texto: str) -> str:
    sem_acento = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()
    return " ".join(sem_acento.upper().split())


def nome_orgao(gasto: Gasto) -> str:
    cnpj = gasto.detalhes.get("orgao_cnpj", "")
    if cnpj in NOMES_ORGAOS:
        return NOMES_ORGAOS[cnpj]
    return NOMES_ORGAOS_POR_NOME.get(_normalizar(gasto.orgao), f"O órgão {gasto.orgao}")


def fornecedor_com_documento(gasto: Gasto) -> str:
    if not gasto.fornecedor_documento:
        return gasto.fornecedor_nome
    return f"{gasto.fornecedor_nome} ({documento(gasto.fornecedor_documento)})"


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
        f"Fornecedor: {fornecedor_com_documento(gasto)}",
        f"Valor: {brl(gasto.valor)}",
    ]
    d = gasto.detalhes
    if gasto.fase is Fase.CONTRATACAO:
        modalidade, processo = d.get("modalidade"), d.get("processo")
        if modalidade or processo:
            partes = [p for p in (modalidade, f"processo {processo}" if processo else "") if p]
            linhas.append(f"Modalidade: {', '.join(partes)}")
    else:
        for rotulo, chave in (
            ("Número do empenho", "numero_empenho"),
            ("Natureza da despesa", "natureza"),
            ("Processo", "processo"),
            ("Contrato", "contrato"),
            ("Fonte do recurso", "fonte_recurso"),
        ):
            if d.get(chave):
                linhas.append(f"{rotulo}: {d[chave]}")
    if EXPLICACAO_FASE[gasto.fase]:
        linhas += ["", EXPLICACAO_FASE[gasto.fase]]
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
