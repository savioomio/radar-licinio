"""Formatação de valores e datas no padrão brasileiro.

Tudo aqui é determinístico e sem dependência de locale do sistema: o mesmo
valor sai igual no Mac e no CI. Valores monetários são sempre ``Decimal``,
nunca ``float``, para não arredondar centavos.
"""

from __future__ import annotations

from datetime import date
from decimal import ROUND_HALF_EVEN, Decimal

_CENTAVO = Decimal("0.01")

MESES = (
    "janeiro",
    "fevereiro",
    "março",
    "abril",
    "maio",
    "junho",
    "julho",
    "agosto",
    "setembro",
    "outubro",
    "novembro",
    "dezembro",
)


def brl(valor: Decimal) -> str:
    """Formata ``valor`` como moeda: ``Decimal("718601")`` vira ``R$ 718.601,00``.

    Valores negativos (estornos) saem como ``-R$ 1.234,56``.
    """
    if not isinstance(valor, Decimal):
        raise TypeError(f"valor monetário precisa ser Decimal, veio {type(valor).__name__}")
    q = valor.quantize(_CENTAVO, rounding=ROUND_HALF_EVEN)
    sinal = "-" if q < 0 else ""
    inteiro, _, cent = f"{abs(q):.2f}".partition(".")
    grupos: list[str] = []
    while len(inteiro) > 3:
        grupos.insert(0, inteiro[-3:])
        inteiro = inteiro[:-3]
    grupos.insert(0, inteiro)
    return f"{sinal}R$ {'.'.join(grupos)},{cent}"


def data_curta(d: date) -> str:
    """``date(2026, 6, 19)`` vira ``19/06/2026``."""
    return d.strftime("%d/%m/%Y")


def data_extenso(d: date) -> str:
    """``date(2026, 6, 19)`` vira ``19 de junho de 2026``."""
    return f"{d.day} de {MESES[d.month - 1]} de {d.year}"


def documento(ni: str) -> str:
    """Formata CNPJ por inteiro e mascara CPF.

    CNPJ é de empresa e público. CPF é de pessoa física: mostra só os seis
    dígitos do meio, como faz o Portal da Transparência federal
    (``***.456.789-**``).
    """
    dig = "".join(c for c in ni if c.isdigit())
    if len(dig) == 14:
        return f"{dig[:2]}.{dig[2:5]}.{dig[5:8]}/{dig[8:12]}-{dig[12:]}"
    if len(dig) == 11:
        return f"***.{dig[3:6]}.{dig[6:9]}-**"
    raise ValueError(f"documento com {len(dig)} dígitos: não é CPF nem CNPJ")
