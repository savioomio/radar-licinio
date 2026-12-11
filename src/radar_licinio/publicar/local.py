"""Gera o post numa pasta local, para revisão antes de qualquer publicação.

Cada gasto vira uma pasta ``AAAA-MM-DD_<fase>_<fornecedor>_<id curto>`` com:

- ``post.png``: a imagem;
- ``legenda.txt``: o texto completo, pronto para colar;
- ``gasto.json``: os dados exatos que geraram o post, com a fonte.
"""

from __future__ import annotations

import hashlib
import json
import re
import unicodedata
from dataclasses import asdict
from pathlib import Path
from typing import Any

from radar_licinio.imagem import renderizar
from radar_licinio.modelo import Gasto
from radar_licinio.post import montar


def _slug(texto: str, limite: int = 40) -> str:
    sem_acento = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", sem_acento.lower()).strip("-")[:limite].rstrip("-")


def nome_da_pasta(gasto: Gasto) -> str:
    curto = hashlib.sha256(gasto.id.encode()).hexdigest()[:8]
    return f"{gasto.data:%Y-%m-%d}_{gasto.fase.value}_{_slug(gasto.fornecedor_nome)}_{curto}"


def _serializar(gasto: Gasto) -> dict[str, Any]:
    dados = asdict(gasto)
    dados["fase"] = gasto.fase.value
    dados["valor"] = str(gasto.valor)
    dados["data"] = gasto.data.isoformat()
    return dados


def gerar(gasto: Gasto, raiz: Path) -> Path:
    pasta = raiz / nome_da_pasta(gasto)
    pasta.mkdir(parents=True, exist_ok=True)
    post = montar(gasto)
    renderizar(gasto, pasta / "post.png")
    (pasta / "legenda.txt").write_text(post.legenda + "\n", encoding="utf-8")
    (pasta / "gasto.json").write_text(
        json.dumps(_serializar(gasto), ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return pasta
