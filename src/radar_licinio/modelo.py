"""Modelo de dados comum a todas as fontes.

Cada fonte (PNCP, portal da Prefeitura, TCM-BA...) converte o que recebe num
``Gasto``. O resto do sistema (conferência, post, estado, publicação) só
conhece ``Gasto`` e não sabe de onde ele veio.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from enum import StrEnum


class Fase(StrEnum):
    """Etapa do gasto público.

    ``CONTRATACAO`` é o resultado homologado de uma licitação ou contratação
    direta: o compromisso de comprar. As outras três são as fases da execução
    da despesa (Lei 4.320/1964): empenho reserva o dinheiro, liquidação
    confirma a entrega e pagamento é o dinheiro saindo.
    """

    CONTRATACAO = "contratacao"
    EMPENHO = "empenho"
    LIQUIDACAO = "liquidacao"
    PAGAMENTO = "pagamento"


@dataclass(frozen=True, slots=True)
class Gasto:
    """Um fato de gasto público, já normalizado e pronto para virar post.

    ``id`` é estável entre execuções e único entre fontes: é a chave usada
    para nunca publicar o mesmo gasto duas vezes.
    """

    id: str
    fase: Fase
    orgao: str
    fornecedor_nome: str
    fornecedor_documento: str
    valor: Decimal
    objeto: str
    data: date
    fonte_nome: str
    fonte_url: str
    detalhes: dict[str, str] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not isinstance(self.valor, Decimal):
            raise TypeError("valor precisa ser Decimal")
        for nome in ("id", "orgao", "fornecedor_nome", "objeto", "fonte_url"):
            if not getattr(self, nome).strip():
                raise ValueError(f"campo obrigatório vazio: {nome}")

    @property
    def pessoa_fisica(self) -> bool:
        """Favorecido pessoa física (CPF): nunca vira post individual (ADR 0010)."""
        return self.detalhes.get("tipo_documento") == "CPF"

    def bate_com(self, conferido: Gasto) -> bool:
        """``conferido`` (lido de novo na fonte) confirma este gasto?

        Fornecedor, valor, objeto e data têm de ser idênticos. O documento só
        entra na comparação quando a lista já o trazia: há fontes em que ele só
        aparece no detalhe.
        """
        iguais = (
            self.fornecedor_nome == conferido.fornecedor_nome
            and self.valor == conferido.valor
            and self.objeto == conferido.objeto
            and self.data == conferido.data
        )
        if self.fornecedor_documento:
            iguais = iguais and self.fornecedor_documento == conferido.fornecedor_documento
        return iguais
