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

    def campos_conferidos(self) -> tuple[str, str, Decimal, str, date]:
        """Os campos que precisam bater com a fonte antes de publicar."""
        return (
            self.fornecedor_nome,
            self.fornecedor_documento,
            self.valor,
            self.objeto,
            self.data,
        )
