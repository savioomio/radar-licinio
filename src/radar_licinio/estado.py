"""Memória local do que já foi gerado e publicado (SQLite).

É o que garante que o mesmo gasto nunca sai duas vezes, mesmo que a fonte o
devolva de novo em toda execução. Fica fora do repositório, na pasta de
dados (``RADAR_DADOS``).

Gasto com pessoa física fica registrado só com valor, data, órgão e natureza
(``situacao = 'pessoa_fisica'``), sem nome nem documento, para entrar em
totais agregados e não ser consultado de novo (ADR 0010).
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
    endereco_post TEXT,
    situacao      TEXT NOT NULL DEFAULT 'gerado',
    orgao         TEXT,
    natureza      TEXT
);
CREATE TABLE IF NOT EXISTS execucoes (
    fonte      TEXT,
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
        self._migrar()

    def _migrar(self) -> None:
        """Acrescenta as colunas da v0.2 num banco criado pela v0.1."""

        def colunas(tabela: str) -> set[str]:
            return {linha[1] for linha in self._db.execute(f"PRAGMA table_info({tabela})")}

        with self._db:
            novas_gastos = {
                "situacao": "TEXT NOT NULL DEFAULT 'gerado'",
                "orgao": "TEXT",
                "natureza": "TEXT",
            }
            existentes = colunas("gastos")
            for nome, tipo in novas_gastos.items():
                if nome not in existentes:
                    self._db.execute(f"ALTER TABLE gastos ADD COLUMN {nome} {tipo}")
            if "fonte" not in colunas("execucoes"):
                self._db.execute("ALTER TABLE execucoes ADD COLUMN fonte TEXT")
                # Até a v0.1 só existia a fonte PNCP.
                self._db.execute("UPDATE execucoes SET fonte = 'PNCP' WHERE fonte IS NULL")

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
                " pasta_post, gerado_em, situacao, orgao, natureza)"
                " VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'gerado', ?, ?)",
                (
                    gasto.id,
                    gasto.fase.value,
                    gasto.fornecedor_nome,
                    str(gasto.valor),
                    gasto.data.isoformat(),
                    gasto.fonte_url,
                    str(pasta_post),
                    _agora(),
                    gasto.orgao,
                    gasto.detalhes.get("natureza", ""),
                ),
            )

    def registrar_pessoa_fisica(self, gasto: Gasto) -> None:
        """Registra sem nome, sem documento e sem link (o link leva ao nome)."""
        with self._db:
            self._db.execute(
                "INSERT INTO gastos (id, fase, fornecedor, valor, data, fonte_url,"
                " gerado_em, situacao, orgao, natureza)"
                " VALUES (?, ?, '', ?, ?, '', ?, 'pessoa_fisica', ?, ?)",
                (
                    gasto.id,
                    gasto.fase.value,
                    str(gasto.valor),
                    gasto.data.isoformat(),
                    _agora(),
                    gasto.orgao,
                    gasto.detalhes.get("natureza", ""),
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
            "SELECT id, pasta_post FROM gastos WHERE situacao = 'gerado'"
            " AND publicado_em IS NULL ORDER BY data, id"
        )
        return [(str(i), str(p)) for i, p in cur.fetchall()]

    def contagem(self) -> tuple[int, int]:
        cur = self._db.execute(
            "SELECT COUNT(*), COUNT(publicado_em) FROM gastos WHERE situacao = 'gerado'"
        )
        total, publicados = cur.fetchone()
        return int(total), int(publicados)

    def contagem_pessoa_fisica(self) -> int:
        cur = self._db.execute("SELECT COUNT(*) FROM gastos WHERE situacao = 'pessoa_fisica'")
        return int(cur.fetchone()[0])

    # --------------------------------------------------------------- execuções

    def iniciar_execucao(self, fonte: str, desde: date, ate: date) -> int:
        with self._db:
            cur = self._db.execute(
                "INSERT INTO execucoes (fonte, inicio, desde, ate) VALUES (?, ?, ?, ?)",
                (fonte, _agora(), desde.isoformat(), ate.isoformat()),
            )
        return int(cur.lastrowid or 0)

    def concluir_execucao(self, execucao: int, novos: int, erro: str | None = None) -> None:
        with self._db:
            self._db.execute(
                "UPDATE execucoes SET fim = ?, novos = ?, erro = ? WHERE rowid = ?",
                (_agora(), novos, erro, execucao),
            )

    def ultima_execucao_ok(self, fonte: str | None = None) -> date | None:
        """Data final (``ate``) da última execução sem erro (da fonte, se dada)."""
        sql = "SELECT ate FROM execucoes WHERE fim IS NOT NULL AND erro IS NULL"
        args: tuple[str, ...] = ()
        if fonte is not None:
            sql += " AND fonte = ?"
            args = (fonte,)
        cur = self._db.execute(sql + " ORDER BY rowid DESC LIMIT 1", args)
        linha = cur.fetchone()
        return date.fromisoformat(linha[0]) if linha else None
