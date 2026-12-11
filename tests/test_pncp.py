import itertools
from datetime import date
from decimal import Decimal

import pytest

from radar_licinio.fontes.base import ErroDeFonte
from radar_licinio.fontes.pncp import FontePNCP, _janelas
from radar_licinio.modelo import Fase
from tests.conftest import ApiFalsa, compra, item, resultado

DESDE, ATE = date(2026, 1, 1), date(2026, 12, 10)


def fonte(api: ApiFalsa) -> FontePNCP:
    return FontePNCP(codigo_ibge="2919405", obter=api)


def test_homologada_vira_gasto_somando_itens_do_mesmo_fornecedor(api: ApiFalsa) -> None:
    api.compras[8] = compra(8)
    api.itens[8] = [item(1), item(2)]
    api.resultados[(8, 1)] = [resultado(1, "11222333000144", "CONSTRUTORA X LTDA", "1000.10")]
    api.resultados[(8, 2)] = [
        resultado(2, "11222333000144", "CONSTRUTORA X LTDA", "2000.25", "2026-07-02")
    ]

    [g] = fonte(api).buscar(DESDE, ATE)

    assert g.fase is Fase.CONTRATACAO
    assert g.valor == Decimal("3000.35")
    assert g.data == date(2026, 7, 2)
    assert g.fornecedor_nome == "CONSTRUTORA X LTDA"
    assert g.objeto == "Pavimentação de ruas com espaços extras"
    assert g.fonte_url == "https://pncp.gov.br/app/editais/14108286000138/2026/8"
    assert g.id == "pncp:14108286000138-1-000008/2026:11222333000144"
    assert g.detalhes["orgao_cnpj"] == "14108286000138"


def test_um_gasto_por_fornecedor(api: ApiFalsa) -> None:
    api.compras[2] = compra(2)
    api.itens[2] = [item(1), item(2)]
    api.resultados[(2, 1)] = [resultado(1, "11111111000111", "A LTDA", "10")]
    api.resultados[(2, 2)] = [resultado(2, "22222222000122", "B LTDA", "20")]

    gastos = fonte(api).buscar(DESDE, ATE)

    assert [(g.fornecedor_nome, g.valor) for g in gastos] == [
        ("A LTDA", Decimal("10")),
        ("B LTDA", Decimal("20")),
    ]


def test_item_em_andamento_segura_a_contratacao_inteira(api: ApiFalsa) -> None:
    api.compras[3] = compra(3)
    api.itens[3] = [item(1), item(2, situacao=1, tem_resultado=False)]
    api.resultados[(3, 1)] = [resultado(1, "11111111000111", "A LTDA", "10")]

    assert fonte(api).buscar(DESDE, ATE) == []


def test_resultado_cancelado_e_ignorado(api: ApiFalsa) -> None:
    api.compras[4] = compra(4)
    api.itens[4] = [item(1)]
    api.resultados[(4, 1)] = [
        resultado(1, "11111111000111", "A LTDA", "10", cancelado=True),
        resultado(1, "22222222000122", "B LTDA", "12"),
    ]

    [g] = fonte(api).buscar(DESDE, ATE)
    assert g.fornecedor_nome == "B LTDA"


def test_orgao_de_outra_esfera_e_ignorado(api: ApiFalsa) -> None:
    api.compras[5] = compra(5, esfera="E")
    api.itens[5] = [item(1)]
    api.resultados[(5, 1)] = [resultado(1, "11111111000111", "A LTDA", "10")]

    assert fonte(api).buscar(DESDE, ATE) == []


def test_paginacao_das_contratacoes(api: ApiFalsa) -> None:
    for seq in (1, 2, 3):
        api.compras[seq] = compra(seq)
        api.itens[seq] = [item(1)]
        api.resultados[(seq, 1)] = [resultado(1, f"1111111100{seq:04d}", f"F{seq} LTDA", "5")]

    assert len(fonte(api).buscar(DESDE, ATE)) == 3


def test_fornecedor_com_dois_nomes_e_erro(api: ApiFalsa) -> None:
    api.compras[6] = compra(6)
    api.itens[6] = [item(1), item(2)]
    api.resultados[(6, 1)] = [resultado(1, "11111111000111", "A LTDA", "10")]
    api.resultados[(6, 2)] = [resultado(2, "11111111000111", "A LTDA ME", "10")]

    with pytest.raises(ErroDeFonte):
        fonte(api).buscar(DESDE, ATE)


def test_conferir_consulta_a_fonte_de_novo(api: ApiFalsa) -> None:
    api.compras[8] = compra(8)
    api.itens[8] = [item(1)]
    api.resultados[(8, 1)] = [resultado(1, "11222333000144", "CONSTRUTORA X LTDA", "100")]
    f = fonte(api)
    [g] = f.buscar(DESDE, ATE)

    assert f.conferir(g) == g

    api.resultados[(8, 1)][0]["valorTotalHomologado"] = Decimal("999")
    conferido = f.conferir(g)
    assert conferido is not None
    assert conferido.valor == Decimal("999")

    del api.compras[8]
    assert f.conferir(g) is None


def test_janelas_respeitam_limite_de_365_dias() -> None:
    js = _janelas(date(2024, 1, 1), date(2026, 12, 10))
    assert js[0][0] == date(2024, 1, 1)
    assert js[-1][1] == date(2026, 12, 10)
    for ini, fim in js:
        assert (fim - ini).days <= 364
    for (_, fim), (ini, _) in itertools.pairwise(js):
        assert (ini - fim).days == 1
