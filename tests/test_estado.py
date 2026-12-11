import sqlite3
from datetime import date
from pathlib import Path

from radar_licinio.estado import Estado

ESQUEMA_V01 = """
CREATE TABLE gastos (
    id TEXT PRIMARY KEY, fase TEXT NOT NULL, fornecedor TEXT NOT NULL, valor TEXT NOT NULL,
    data TEXT NOT NULL, fonte_url TEXT NOT NULL, pasta_post TEXT, gerado_em TEXT NOT NULL,
    publicado_em TEXT, destino TEXT, endereco_post TEXT
);
CREATE TABLE execucoes (
    inicio TEXT NOT NULL, fim TEXT, desde TEXT NOT NULL, ate TEXT NOT NULL,
    novos INTEGER, erro TEXT
);
INSERT INTO gastos VALUES ('pncp:x', 'contratacao', 'EMPRESA LTDA', '10', '2026-06-30',
    'https://pncp.gov.br/x', '/tmp/p', '2026-12-10T00:00:00+00:00', NULL, NULL, NULL);
INSERT INTO execucoes VALUES ('2026-12-10T00:00:00+00:00', '2026-12-10T00:05:00+00:00',
    '2025-12-10', '2026-12-10', 1, NULL);
"""


def test_migra_banco_da_v01(tmp_path: Path) -> None:
    caminho = tmp_path / "estado.sqlite"
    db = sqlite3.connect(caminho)
    db.executescript(ESQUEMA_V01)
    db.close()

    estado = Estado(caminho)

    assert estado.conhecido("pncp:x")
    assert estado.contagem() == (1, 0)
    assert estado.ultima_execucao_ok("PNCP") == date(2026, 12, 10)
    assert estado.ultima_execucao_ok("Solar") is None
    estado.fechar()
    # abrir de novo não migra duas vezes
    Estado(caminho).fechar()
