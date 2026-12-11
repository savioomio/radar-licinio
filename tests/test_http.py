import io
import urllib.error
from email.message import Message
from typing import Any

import pytest

from radar_licinio import http


class Resposta:
    def __init__(self, corpo: bytes, status: int = 200) -> None:
        self._corpo, self.status = corpo, status

    def read(self) -> bytes:
        return self._corpo

    def __enter__(self) -> "Resposta":
        return self

    def __exit__(self, *a: Any) -> None:
        return None


def _erro(codigo: int, retry_after: str | None = None) -> urllib.error.HTTPError:
    h = Message()
    if retry_after:
        h["Retry-After"] = retry_after
    return urllib.error.HTTPError("https://x", codigo, "erro", h, io.BytesIO(b""))


def test_so_https() -> None:
    with pytest.raises(ValueError):
        http.obter_json("http://pncp.gov.br/api")


def test_decimal_e_204(monkeypatch: pytest.MonkeyPatch) -> None:
    respostas = iter([Resposta(b'{"v": 974460.84}'), Resposta(b"", 204)])
    monkeypatch.setattr(http.urllib.request, "urlopen", lambda *a, **k: next(respostas))
    assert str(http.obter_json("https://x", dormir=lambda s: None)["v"]) == "974460.84"
    assert http.obter_json("https://x", dormir=lambda s: None) is None


def test_429_espera_e_tenta_de_novo(monkeypatch: pytest.MonkeyPatch) -> None:
    eventos: list[Any] = [_erro(429), _erro(429, "5"), Resposta(b"[]")]

    def urlopen(*a: Any, **k: Any) -> Resposta:
        e = eventos.pop(0)
        if isinstance(e, Exception):
            raise e
        return e

    esperas: list[float] = []
    monkeypatch.setattr(http.urllib.request, "urlopen", urlopen)
    assert http.obter_json("https://x", dormir=esperas.append) == []
    longas = [s for s in esperas if s > http.INTERVALO_MINIMO]
    assert longas == [http.ESPERA_429, http.ESPERA_429 * 2]


def test_404_nao_tenta_de_novo(monkeypatch: pytest.MonkeyPatch) -> None:
    chamadas = []

    def urlopen(*a: Any, **k: Any) -> Resposta:
        chamadas.append(1)
        raise _erro(404)

    monkeypatch.setattr(http.urllib.request, "urlopen", urlopen)
    with pytest.raises(urllib.error.HTTPError):
        http.obter_json("https://x", dormir=lambda s: None)
    assert len(chamadas) == 1
