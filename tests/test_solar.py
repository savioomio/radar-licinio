"""Fonte Solar com respostas sintéticas no formato real do portal.

Nomes, CPFs e CNPJs abaixo são inventados.
"""

from __future__ import annotations

import json
import urllib.parse
from datetime import date
from decimal import Decimal

import pytest

from radar_licinio.fontes.base import ErroDeFonte
from radar_licinio.fontes.solar import (
    FontePortalSolar,
    campos_do_detalhe,
    link_detalhe,
    meses,
    nome_limpo,
    valor,
)
from radar_licinio.modelo import Fase


def linha(chave: str, data: str, nome: str, valor_: str, **extra: str) -> dict[str, str]:
    base = {
        "CHAVE": chave,
        "Data": data,
        "PES_NOME": nome,
        "VALORCHAR": valor_,
        "ORG_NOME": "FUNDO MUNICIPAL DE SAUDE",
        "EMP_HISTORICO": "VALOR QUE SE EMPENHA PARA ATENDER DESPESAS COM SERVIÇOS MÉDICOS.",
        "NUMERO_DESPESA": "1533/1",
        "CAT_NOME": "OUTROS SERVIÇOS DE TERCEIROS - PESSOA JURÍDICA",
        "Tipo_Nota": "Global",
    }
    base.update(extra)
    return base


def detalhe_html(campos: dict[str, str], ocultos: dict[str, str]) -> str:
    """Imita o JavaScript que a página de detalhe da Webrun gera."""
    partes = []
    n = 1145377
    for nome, val in campos.items():
        partes.append(
            f"d.c_{n} = new HTMLEdit('PTP', 8818, {n}, 27, 100, 126, 21, 'Rótulo', "
            f"'{val.replace(chr(39), chr(92) + chr(39))}');\nd.c_{n}.field = '{nome}';"
        )
        n += 1
    for nome, val in ocultos.items():
        partes.append(
            f"d.c_{n} = new HTMLHidden('PTP', 8818, {n}, '{val}');\nd.c_{n}.field = '{nome}';"
        )
        n += 1
    return "\n".join(partes)


class PortalFalso:
    """Responde como o portal: guarda o período pedido e exporta o mês."""

    def __init__(self) -> None:
        self.linhas: list[dict[str, str]] = []
        self.detalhes: dict[str, str] = {}
        self.sessoes = 0
        self.periodos: list[tuple[str, str]] = []
        self.exportacao_quebrada = False

    def __call__(self) -> SessaoFalsa:
        self.sessoes += 1
        return SessaoFalsa(self)


class SessaoFalsa:
    def __init__(self, portal: PortalFalso) -> None:
        self.portal = portal
        self.periodo: tuple[str, str] | None = None

    def get(self, url: str) -> bytes:
        if "WFRGridExport" in url:
            if self.portal.exportacao_quebrada:
                return b"<html>erro</html>"
            assert self.periodo is not None, "exportou sem aplicar o filtro"
            ini, fim = (date(*map(int, reversed(p.split("/")))) for p in self.periodo)
            dados = [
                x
                for x in self.portal.linhas
                if ini <= date(*map(int, reversed(x["Data"].split("/")))) <= fim
            ]
            return json.dumps({"data": {"result": dados}}, ensure_ascii=False).encode("cp1252")
        if "openform.do" in url and "formID=8818" in url:
            filtro = urllib.parse.unquote(url.split("filter=")[1].split("&")[0])
            return self.portal.detalhes.get(filtro.split("=")[1], "").encode("cp1252")
        return b"<html></html>"

    def post(self, url: str, dados: dict[str, str]) -> bytes:
        if dados.get("ruleName") == "TRP_TRANSP_DESPESDA_MODIFICAR_CONSULTA":
            self.periodo = (dados["P_0"], dados["P_1"])
            self.portal.periodos.append(self.periodo)
        return b"try { } catch(e) {}"


@pytest.fixture
def portal() -> PortalFalso:
    return PortalFalso()


def fonte(portal: PortalFalso) -> FontePortalSolar:
    return FontePortalSolar(nova_sessao=portal)


def detalhe_pj(chave: str, **mudancas: str) -> str:
    campos = {
        "NUMERO_DESPESA": "1533/1",
        "Data": "10/12/2026",
        "VALORCHAR": "14.000,00",
        "ORG_NOME": "FUNDO MUNICIPAL DE SAUDE",
        "CAT_NOME": "4.4.3.3.0 - OUTROS SERVIÇOS DE TERCEIROS - PESSOA JURÍDICA",
        "FONTERECURSO": "1500 - Recursos não Vinculados de Impostos",
        "TIM_NOME": "Inexigibilidade de Licitação",
        "LIC": "IN265/2026",
        "PES_NOME": "CLINICA EXEMPLO LTDA",
        "NUM_CONTRATO": "367/2026",
        "EMP_HISTORICO": "VALOR QUE SE EMPENHA PARA ATENDER DESPESAS COM SERVIÇOS MÉDICOS.",
    }
    campos.update(mudancas)
    return detalhe_html(campos, {"DOC": "CNPJ", "CHAVE": chave, "DOCUMENTO": "11.222.333/0001-44"})


# ------------------------------------------------------------------ conversões


@pytest.mark.parametrize(
    ("texto", "esperado"),
    [("14000", "14000"), ("3574,97", "3574.97"), ("14.000,00", "14000.00"), ("0,5", "0.5")],
)
def test_valor(texto: str, esperado: str) -> None:
    assert valor(texto) == Decimal(esperado)


@pytest.mark.parametrize("texto", ["", "abc", "NaN"])
def test_valor_ilegivel(texto: str) -> None:
    with pytest.raises(ErroDeFonte):
        valor(texto)


def test_nome_limpo_tira_cpf_colado() -> None:
    assert nome_limpo("FULANO DE TAL - 12345678901") == "FULANO DE TAL"
    assert nome_limpo("FULANO DE TAL 123.456.789-01") == "FULANO DE TAL"
    assert nome_limpo("EMPRESA  X   LTDA") == "EMPRESA X LTDA"


def test_meses_corta_no_mes_civil() -> None:
    assert meses(date(2026, 11, 25), date(2026, 12, 10)) == [
        (date(2026, 11, 25), date(2026, 11, 30)),
        (date(2026, 12, 1), date(2026, 12, 10)),
    ]


def test_campos_do_detalhe_le_visiveis_e_ocultos() -> None:
    html = detalhe_html({"PES_NOME": "D'ÁVILA LTDA"}, {"DOC": "CNPJ"})
    assert campos_do_detalhe(html) == {"PES_NOME": "D'ÁVILA LTDA", "DOC": "CNPJ"}


def test_link_do_detalhe() -> None:
    url = link_detalhe("O-127963")
    assert url.startswith("https://portaldatransparencia.solarinfo.com.br/webrun5/form.jsp?")
    assert "formID=8818" in url
    assert "filter=T1.CHAVE=O-127963" in url
    assert "dataConnection=PM_Licinio_de_Almeida" in url


# ----------------------------------------------------------------------- busca


def test_buscar_exporta_mes_a_mes_e_converte(portal: PortalFalso) -> None:
    portal.linhas = [
        linha("O-1", "28/11/2026", "EMPRESA A LTDA", "3574,97"),
        linha("O-2", "10/12/2026", "EMPRESA B LTDA", "14000"),
        linha("O-3", "20/11/2026", "FORA DA JANELA LTDA", "1"),
    ]

    gastos = fonte(portal).buscar(date(2026, 11, 25), date(2026, 12, 10))

    assert portal.periodos == [("25/11/2026", "30/11/2026"), ("01/12/2026", "10/12/2026")]
    assert [g.id for g in gastos] == ["solar:empenho:O-1", "solar:empenho:O-2"]
    g = gastos[0]
    assert g.fase is Fase.EMPENHO
    assert g.valor == Decimal("3574.97")
    assert g.data == date(2026, 11, 28)
    assert g.fornecedor_documento == ""
    assert g.detalhes["chave"] == "O-1"
    assert g.fonte_url == link_detalhe("O-1")


def test_exportacao_que_nao_e_json_e_erro(portal: PortalFalso) -> None:
    portal.exportacao_quebrada = True
    with pytest.raises(ErroDeFonte):
        fonte(portal).buscar(date(2026, 12, 1), date(2026, 12, 10))


def test_chave_invalida_e_erro(portal: PortalFalso) -> None:
    portal.linhas = [linha("", "10/12/2026", "EMPRESA LTDA", "1")]
    with pytest.raises(ErroDeFonte):
        fonte(portal).buscar(date(2026, 12, 1), date(2026, 12, 10))


# ------------------------------------------------------------------ conferência


def test_conferir_pessoa_juridica_traz_cnpj_processo_e_contrato(portal: PortalFalso) -> None:
    portal.linhas = [linha("O-127963", "10/12/2026", "CLINICA EXEMPLO LTDA", "14000")]
    portal.detalhes["O-127963"] = detalhe_pj("O-127963")
    f = fonte(portal)
    [g] = f.buscar(date(2026, 12, 1), date(2026, 12, 10))

    c = f.conferir(g)

    assert c is not None
    assert g.bate_com(c)
    assert c.fornecedor_documento == "11222333000144"
    assert c.detalhes["tipo_documento"] == "CNPJ"
    assert c.detalhes["processo"] == "Inexigibilidade de Licitação IN265/2026"
    assert c.detalhes["contrato"] == "367/2026"
    assert not c.pessoa_fisica


def test_conferir_pessoa_fisica_nunca_guarda_cpf(portal: PortalFalso) -> None:
    portal.linhas = [linha("O-9", "10/12/2026", "FULANA DE TAL", "300")]
    html = detalhe_pj("O-9", PES_NOME="FULANA DE TAL", VALORCHAR="300,00")
    portal.detalhes["O-9"] = html.replace("'CNPJ'", "'CPF'").replace(
        "11.222.333/0001-44", "123.456.789-01"
    )
    f = fonte(portal)
    [g] = f.buscar(date(2026, 12, 1), date(2026, 12, 10))

    c = f.conferir(g)

    assert c is not None
    assert c.pessoa_fisica
    assert c.fornecedor_documento == ""
    assert "12345678901" not in repr(c)


def test_conferir_detecta_valor_diferente(portal: PortalFalso) -> None:
    portal.linhas = [linha("O-5", "10/12/2026", "CLINICA EXEMPLO LTDA", "14000")]
    portal.detalhes["O-5"] = detalhe_pj("O-5", VALORCHAR="15.000,00")
    f = fonte(portal)
    [g] = f.buscar(date(2026, 12, 1), date(2026, 12, 10))
    c = f.conferir(g)
    assert c is not None
    assert not g.bate_com(c)


def test_conferir_sem_detalhe_devolve_none(portal: PortalFalso) -> None:
    portal.linhas = [linha("O-7", "10/12/2026", "EMPRESA LTDA", "1")]
    f = fonte(portal)
    [g] = f.buscar(date(2026, 12, 1), date(2026, 12, 10))
    assert f.conferir(g) is None


def test_tipo_de_documento_desconhecido_e_erro(portal: PortalFalso) -> None:
    portal.linhas = [linha("O-8", "10/12/2026", "CLINICA EXEMPLO LTDA", "14000")]
    portal.detalhes["O-8"] = detalhe_pj("O-8").replace("'CNPJ'", "'???'")
    f = fonte(portal)
    [g] = f.buscar(date(2026, 12, 1), date(2026, 12, 10))
    with pytest.raises(ErroDeFonte):
        f.conferir(g)
