"""Memória local do que já foi gerado e publicado (SQLite).

É o que garante que o mesmo gasto nunca sai duas vezes, mesmo que a fonte o
devolva de novo em toda execução. Fica fora do repositório, na pasta de
dados (``RADAR_DADOS``).
"""

from __future__ import annotations

import sqlite3
from datetime import UTC, date, datetime
from pathlib import Path

from radar_licinio.modelo import Gasto

_ESQUEMA = """
CREATE TABLE IF NOT EXISTS gastos (
    id            TEXT PRIMARY KEY,
    fase          TEXT NOT NULL,
    fornecedor    TEXT NOT NULL,
    valor         TEXT NOT NULL,
    data          TEXT NOT NULL,
    fonte_url     TEXT NOT NULL,
    pasta_post    TEXT,
    gerado_em     TEXT NOT NULL,
    publicado_em  TEXT,
    destino       TEXT,
    endereco_post TEXT
);
CREATE TABLE IF NOT EXISTS execucoes (
    inicio     TEXT NOT NULL,
    fim        TEXT,
    desde      TEXT NOT NULL,
    ate        TEXT NOT NULL,
    novos      INTEGER,
    erro       TEXT
);
"""


def _agora() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


class Estado:
    def __init__(self, caminho: Path) -> None:
        caminho.parent.mkdir(parents=True, exist_ok=True)
        self._db = sqlite3.connect(caminho)
        self._db.executescript(_ESQUEMA)

    def fechar(self) -> None:
        self._db.close()

    # ------------------------------------------------------------------ gastos

    def conhecido(self, gasto_id: str) -> bool:
        cur = self._db.execute("SELECT 1 FROM gastos WHERE id = ?", (gasto_id,))
        return cur.fetchone() is not None

    def registrar_gerado(self, gasto: Gasto, pasta_post: Path) -> None:
        with self._db:
            self._db.execute(
                "INSERT INTO gastos (id, fase, fornecedor, valor, data, fonte_url,"
                " pasta_post, gerado_em) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    gasto.id,
                    gasto.fase.value,
                    gasto.fornecedor_nome,
                    str(gasto.valor),
                    gasto.data.isoformat(),
                    gasto.fonte_url,
                    str(pasta_post),
                    _agora(),
                ),
            )

    def registrar_publicado(self, gasto_id: str, destino: str, endereco: str) -> None:
        with self._db:
            cur = self._db.execute(
                "UPDATE gastos SET publicado_em = ?, destino = ?, endereco_post = ?"
                " WHERE id = ? AND publicado_em IS NULL",
                (_agora(), destino, endereco, gasto_id),
            )
            if cur.rowcount != 1:
                raise RuntimeError(f"gasto {gasto_id} não gerado ou já publicado")

    def pendentes_de_publicacao(self) -> list[tuple[str, str]]:
        """``(id, pasta_post)`` dos posts gerados e ainda não publicados."""
        cur = self._db.execute(
            "SELECT id, pasta_post FROM gastos WHERE publicado_em IS NULL ORDER BY data, id"
        )
        return [(str(i), str(p)) for i, p in cur.fetchall()]

    def contagem(self) -> tuple[int, int]:
        cur = self._db.execute("SELECT COUNT(*), COUNT(publicado_em) FROM gastos")
        total, publicados = cur.fetchone()
        return int(total), int(publicados)

    # --------------------------------------------------------------- execuções

    def iniciar_execucao(self, desde: date, ate: date) -> int:
        with self._db:
            cur = self._db.execute(
                "INSERT INTO execucoes (inicio, desde, ate) VALUES (?, ?, ?)",
                (_agora(), desde.isoformat(), ate.isoformat()),
            )
        return int(cur.lastrowid or 0)

    def concluir_execucao(self, execucao: int, novos: int, erro: str | None = None) -> None:
        with self._db:
            self._db.execute(
                "UPDATE execucoes SET fim = ?, novos = ?, erro = ? WHERE rowid = ?",
                (_agora(), novos, erro, execucao),
            )

    def ultima_execucao_ok(self) -> date | None:
        """Data final (``ate``) da última execução concluída sem erro."""
        cur = self._db.execute(
            "SELECT ate FROM execucoes WHERE fim IS NOT NULL AND erro IS NULL"
            " ORDER BY rowid DESC LIMIT 1"
        )
        linha = cur.fetchone()
        return date.fromisoformat(linha[0]) if linha else None
