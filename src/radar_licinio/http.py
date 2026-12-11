"""Cliente HTTP mínimo, só com a biblioteca padrão.

Faz GET de JSON com tentativas e espera exponencial. Valores decimais da
resposta viram ``Decimal`` já na leitura, para nenhum centavo passar por
``float``.
"""

from __future__ import annotations

import json
import logging
import time
import urllib.error
import urllib.request
from collections.abc import Callable
from decimal import Decimal
from typing import Any

from radar_licinio import __version__

log = logging.getLogger(__name__)

USER_AGENT = f"radar-licinio/{__version__} (+https://github.com/savioomio/radar-licinio)"

# Assinatura usada pelas fontes; os testes injetam uma função falsa.
ObterJson = Callable[[str], Any]


# Intervalo mínimo entre duas requisições: o PNCP devolve 429 quando recebe
# rajadas, e um robô cívico não deve pesar no servidor público.
INTERVALO_MINIMO = 1.5
ESPERA_429 = 30.0
_ultima_requisicao = 0.0


def _respeitar_intervalo(dormir: Callable[[float], None], relogio: Callable[[], float]) -> None:
    global _ultima_requisicao
    falta = _ultima_requisicao + INTERVALO_MINIMO - relogio()
    if falta > 0:
        dormir(falta)
    _ultima_requisicao = relogio()


def _retry_after(e: urllib.error.HTTPError) -> float | None:
    bruto = e.headers.get("Retry-After") if e.headers else None
    try:
        return float(bruto) if bruto else None
    except ValueError:
        return None


def obter_json(
    url: str,
    *,
    tentativas: int = 6,
    espera_inicial: float = 2.0,
    timeout: float = 60.0,
    dormir: Callable[[float], None] = time.sleep,
    relogio: Callable[[], float] = time.monotonic,
) -> Any:
    """GET em ``url`` e devolve o JSON decodificado.

    HTTP 204 (sem conteúdo) devolve ``None``. Erros 5xx, 429 e de rede são
    tentados de novo com espera exponencial; no 429 a espera começa em
    ``ESPERA_429`` segundos (ou no ``Retry-After``, se vier). Outro 4xx é erro
    definitivo.
    """
    if not url.startswith("https://"):
        raise ValueError("só HTTPS")
    req = urllib.request.Request(  # noqa: S310 - esquema checado acima
        url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"}
    )
    espera = espera_inicial
    for tentativa in range(1, tentativas + 1):
        _respeitar_intervalo(dormir, relogio)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:  # noqa: S310
                corpo = resp.read()
                if resp.status == 204 or not corpo:
                    return None
                return json.loads(corpo, parse_float=Decimal)
        except urllib.error.HTTPError as e:
            if e.code != 429 and e.code < 500:
                raise
            erro: Exception = e
            if e.code == 429:
                espera = max(espera, _retry_after(e) or ESPERA_429)
        except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
            erro = e
        if tentativa == tentativas:
            raise erro
        log.warning("falha em %s (%s); tentando de novo em %.0fs", url, erro, espera)
        dormir(espera)
        espera *= 2
    raise AssertionError("inalcançável")
