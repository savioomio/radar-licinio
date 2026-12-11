from decimal import Decimal

import pytest
from PIL import Image

from radar_licinio.imagem import ALTURA, LARGURA, renderizar
from radar_licinio.modelo import Fase, Gasto
from radar_licinio.post import montar
from tests.conftest import gasto_exemplo


def test_legenda_traz_fato_valor_fornecedor_data_e_fonte() -> None:
    post = montar(gasto_exemplo())

    assert post.frase == (
        "A Prefeitura de Licínio de Almeida contratou CONSTRUTORA EXEMPLO LTDA "
        "por R$ 974.460,84. Objeto: Pavimentação em paralelepípedo de ruas da sede."
    )
    assert "Resultado homologado em: 30/06/2026" in post.legenda
    assert "Fornecedor: CONSTRUTORA EXEMPLO LTDA (11.222.333/0001-44)" in post.legenda
    assert "Valor: R$ 974.460,84" in post.legenda
    assert "Modalidade: Concorrência - Eletrônica, processo 008/2026" in post.legenda
    assert "https://pncp.gov.br/app/editais/14108286000138/2026/8" in post.legenda
    assert post.titulo == "Contratação de R$ 974.460,84"


@pytest.mark.parametrize(
    ("fase", "inicio"),
    [
        (Fase.CONTRATACAO, "A Prefeitura de Licínio de Almeida contratou"),
        (Fase.EMPENHO, "A Prefeitura de Licínio de Almeida empenhou R$"),
        (Fase.LIQUIDACAO, "A Prefeitura de Licínio de Almeida liquidou R$"),
        (Fase.PAGAMENTO, "Foi pago R$"),
    ],
)
def test_verbo_segue_a_fase(fase: Fase, inicio: str) -> None:
    assert montar(gasto_exemplo(fase=fase)).frase.startswith(inicio)


def test_contratacao_nunca_diz_que_foi_pago_ou_gasto() -> None:
    frase = montar(gasto_exemplo()).frase.lower()
    assert "pago" not in frase
    assert "gast" not in frase


def test_cpf_de_pessoa_fisica_sai_mascarado() -> None:
    legenda = montar(gasto_exemplo(fornecedor_documento="12345678901")).legenda
    assert "12345678901" not in legenda
    assert "***.456.789-**" in legenda


def test_orgao_desconhecido_usa_razao_social() -> None:
    g = gasto_exemplo(orgao="CONSORCIO INTERMUNICIPAL EXEMPLO", detalhes={})
    assert montar(g).frase.startswith("O órgão CONSORCIO INTERMUNICIPAL EXEMPLO contratou")


@pytest.mark.parametrize(
    ("orgao", "esperado"),
    [
        ("FUNDO MUNICIPAL DE SAUDE", "O Fundo Municipal de Saúde de Licínio de Almeida"),
        ("FUNDO MUNICIPAL DE EDUCAÇÃO", "O Fundo Municipal de Educação de Licínio de Almeida"),
        ("PREFEITURA MUNICIPAL DE LICINIO DE ALMEIDA", "A Prefeitura de Licínio de Almeida"),
        ("CÂMARA MUNICIPAL DE LICINIO DE ALMEIDA", "A Câmara Municipal de Licínio de Almeida"),
    ],
)
def test_orgao_conhecido_pelo_nome(orgao: str, esperado: str) -> None:
    assert montar(gasto_exemplo(orgao=orgao, detalhes={})).frase.startswith(esperado)


def test_empenho_sem_cnpj_com_detalhes_e_explicacao() -> None:
    g = gasto_exemplo(
        fase=Fase.EMPENHO,
        orgao="FUNDO MUNICIPAL DE SAUDE",
        fornecedor_documento="",
        detalhes={
            "numero_empenho": "1533/1",
            "natureza": "OUTROS SERVIÇOS DE TERCEIROS - PESSOA JURÍDICA",
            "processo": "Inexigibilidade de Licitação IN265/2026",
            "contrato": "367/2026",
        },
    )
    legenda = montar(g).legenda
    assert "Fornecedor: CONSTRUTORA EXEMPLO LTDA\n" in legenda
    assert "Número do empenho: 1533/1" in legenda
    assert "Contrato: 367/2026" in legenda
    assert "Empenho é a reserva do dinheiro no orçamento" in legenda
    assert "Modalidade" not in legenda


def test_tom_neutro_sem_adjetivos_de_juizo() -> None:
    legenda = montar(gasto_exemplo()).legenda.lower()
    for palavra in ("absurdo", "escândalo", "suspeito", "superfaturad", "desvio", "roubo"):
        assert palavra not in legenda


def test_gasto_recusa_float_e_campo_vazio() -> None:
    with pytest.raises(TypeError):
        gasto_exemplo(valor=10.5)
    with pytest.raises(ValueError):
        gasto_exemplo(fornecedor_nome="  ")


@pytest.mark.parametrize("doc", ["11222333000144", ""])
def test_imagem_no_formato_do_feed(tmp_path, doc: str) -> None:  # type: ignore[no-untyped-def]
    longo = "Aquisição de material " * 60
    g: Gasto = gasto_exemplo(objeto=longo, valor=Decimal("123456789.99"), fornecedor_documento=doc)
    caminho = renderizar(g, tmp_path / "post.png")
    with Image.open(caminho) as img:
        assert img.size == (LARGURA, ALTURA)
