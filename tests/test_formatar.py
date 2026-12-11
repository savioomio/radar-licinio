from datetime import date
from decimal import Decimal

import pytest

from radar_licinio.formatar import brl, data_curta, data_extenso, documento


@pytest.mark.parametrize(
    ("valor", "esperado"),
    [
        (Decimal("0"), "R$ 0,00"),
        (Decimal("5"), "R$ 5,00"),
        (Decimal("999.9"), "R$ 999,90"),
        (Decimal("1000"), "R$ 1.000,00"),
        (Decimal("718601"), "R$ 718.601,00"),
        (Decimal("1234567.891"), "R$ 1.234.567,89"),
        (Decimal("0.005"), "R$ 0,00"),  # meio centavo arredonda para o par
        (Decimal("0.015"), "R$ 0,02"),
        (Decimal("-1234.5"), "-R$ 1.234,50"),
    ],
)
def test_brl(valor: Decimal, esperado: str) -> None:
    assert brl(valor) == esperado


def test_brl_recusa_float() -> None:
    with pytest.raises(TypeError):
        brl(10.5)  # type: ignore[arg-type]


def test_datas() -> None:
    d = date(2026, 3, 9)
    assert data_curta(d) == "09/03/2026"
    assert data_extenso(d) == "9 de março de 2026"


def test_documento_cnpj_inteiro() -> None:
    assert documento("12345678000190") == "12.345.678/0001-90"


def test_documento_cpf_mascarado() -> None:
    assert documento("123.456.789-01") == "***.456.789-**"


def test_documento_invalido() -> None:
    with pytest.raises(ValueError):
        documento("123")
