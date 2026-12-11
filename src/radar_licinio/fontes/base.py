"""Contrato que toda fonte de dados cumpre."""

from __future__ import annotations

from datetime import date
from typing import Protocol

from radar_licinio.modelo import Gasto


class ErroDeFonte(RuntimeError):
    """A fonte não respondeu como esperado (fora do ar, formato mudou etc.)."""


class Fonte(Protocol):
    """Uma origem oficial de gastos.

    ``buscar`` traz os gastos com movimento entre ``desde`` e ``ate``.
    ``conferir`` consulta a fonte de novo, só para aquele gasto, e devolve o
    que ela diz agora (ou ``None`` se o gasto sumiu). É a checagem feita
    imediatamente antes de gerar o post.
    """

    nome: str

    def buscar(self, desde: date, ate: date) -> list[Gasto]: ...

    def conferir(self, gasto: Gasto) -> Gasto | None: ...
