"""Configuração por variáveis de ambiente (ver ``.env.example``).

Nada aqui é segredo. Segredos (token do Instagram, quando houver) ficam no
Keychain do macOS e são lidos só no módulo de publicação correspondente.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

CODIGO_IBGE_LICINIO = "2919405"


def _caminho(var: str, padrao: str) -> Path:
    return Path(os.path.expanduser(os.environ.get(var) or padrao))


def _inteiro(var: str, padrao: int) -> int:
    bruto = os.environ.get(var)
    if not bruto:
        return padrao
    valor = int(bruto)
    if valor < 0:
        raise ValueError(f"{var} não pode ser negativo")
    return valor


@dataclass(frozen=True, slots=True)
class Config:
    dados: Path
    saida: Path
    codigo_ibge: str
    primeira_janela_dias: int
    sobreposicao_dias: int

    @property
    def banco(self) -> Path:
        return self.dados / "estado.sqlite"

    @property
    def log(self) -> Path:
        return self.dados / "radar.log"

    @classmethod
    def do_ambiente(cls) -> Config:
        return cls(
            dados=_caminho("RADAR_DADOS", "~/Library/Application Support/radar-licinio"),
            saida=_caminho("RADAR_SAIDA", "~/Documents/radar-licinio/posts"),
            codigo_ibge=os.environ.get("RADAR_IBGE") or CODIGO_IBGE_LICINIO,
            primeira_janela_dias=_inteiro("RADAR_PRIMEIRA_JANELA_DIAS", 365),
            sobreposicao_dias=_inteiro("RADAR_SOBREPOSICAO_DIAS", 7),
        )
