"""Fonte: empenhos no portal da transparência da Solar Informática (Webrun).

O portal da Prefeitura de Licínio de Almeida aponta para este sistema nos
links de Empenhos, Liquidação e Pagamentos. Validação, endereços e formato em
``docs/fontes-de-dados.md``; decisões no ADR 0010.

Como a coleta funciona, sem navegador e só com o que o portal oferece a
qualquer cidadão:

1. **Lista** (``buscar``): para cada mês da janela, abre uma sessão, aplica o
   filtro de período (a mesma regra que o botão de pesquisa da tela chama) e
   baixa a exportação **JSON** da grade de empenhos.
2. **Detalhe** (``conferir``): para cada empenho novo, abre a página pública
   de detalhe (o mesmo link do botão "Detalhes"). Ela é a conferência antes do
   post e traz o tipo de documento do favorecido (CNPJ ou CPF), o CNPJ, o
   processo e o contrato.

CPF nunca é guardado: do detalhe de pessoa física só se aproveita o tipo.
"""

from __future__ import annotations

import http.cookiejar
import json
import logging
import re
import urllib.parse
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from decimal import Decimal, InvalidOperation
from typing import Any, Protocol

from radar_licinio.fontes.base import ErroDeFonte
from radar_licinio.http import requisitar
from radar_licinio.modelo import Fase, Gasto

log = logging.getLogger(__name__)

BASE = "https://portaldatransparencia.solarinfo.com.br/webrun5"
CONEXAO = "dataConnection=PM_Licinio_de_Almeida&numerotc=232"
NUMEROTC = "232"

FORM_EMPENHOS = "7901"
GRADE_EMPENHOS = "7900"
GUID_GRADE_EMPENHOS = "%7B57EC37BF-33E9-44BD-8EAB-2D3A278A6272%7D_DESPESAS"
COMPONENTE_GRADE = "1082469"
FORM_DETALHE = "8818"

REGRA_AO_ENTRAR = "TRP_TRANSP_DESPESA_AO_ENTRAR"
REGRA_FILTRO = "TRP_TRANSP_DESPESDA_MODIFICAR_CONSULTA"  # sic, o nome no portal é esse

FONTE_NOME = "Portal da Transparência de Licínio de Almeida (Solar Informática)"


class Sessao(Protocol):
    """Uma sessão do portal (cookies próprios). Os testes injetam uma falsa."""

    def get(self, url: str) -> bytes: ...

    def post(self, url: str, dados: dict[str, str]) -> bytes: ...


class SessaoHttp:
    """Sessão real: cookies próprios, ritmo e novas tentativas de ``requisitar``."""

    def __init__(self) -> None:
        self._abridor = urllib.request.build_opener(
            urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar())
        )

    def get(self, url: str) -> bytes:
        return requisitar(url, abridor=self._abridor)[1]

    def post(self, url: str, dados: dict[str, str]) -> bytes:
        corpo = urllib.parse.urlencode(dados, encoding="latin-1").encode("ascii")
        cab = {"Content-Type": "application/x-www-form-urlencoded; charset=ISO-8859-1"}
        return requisitar(url, corpo, abridor=self._abridor, cabecalhos=cab)[1]


# ----------------------------------------------------------------- conversões


def decodificar(corpo: bytes) -> str:
    """O portal serve ISO-8859-1; cp1252 cobre também aspas e travessões."""
    try:
        return corpo.decode("cp1252")
    except UnicodeDecodeError:
        return corpo.decode("latin-1")


def valor(texto: str) -> Decimal:
    """``"14000"``, ``"3574,97"`` e ``"14.000,00"`` viram ``Decimal``."""
    limpo = texto.strip()
    if "," in limpo:
        limpo = limpo.replace(".", "").replace(",", ".")
    try:
        v = Decimal(limpo)
    except InvalidOperation as e:
        raise ErroDeFonte(f"valor ilegível: {texto!r}") from e
    if not v.is_finite():
        raise ErroDeFonte(f"valor ilegível: {texto!r}")
    return v


def data_br(texto: str) -> date:
    return datetime.strptime(texto.strip()[:10], "%d/%m/%Y").date()  # noqa: DTZ007


def nome_limpo(nome: str) -> str:
    """Normaliza espaços e tira qualquer sequência de 11+ dígitos (CPF colado)."""
    sem_doc = re.sub(r"[\s\-–]*\d[\d.\-/]{9,}\d", "", nome)
    return re.sub(r"\s+", " ", sem_doc).strip(" -–")


def _texto(v: object) -> str:
    return re.sub(r"\s+", " ", str(v or "")).strip()


def link_detalhe(chave: str) -> str:
    filtro = urllib.parse.quote(f"T1.CHAVE={chave}", safe="=.")
    return (
        f"{BASE}/form.jsp?sys=PTP&action=openform&formID={FORM_DETALHE}"
        f"&mode=-1&goto=-1&filter={filtro}&{CONEXAO}"
    )


def meses(desde: date, ate: date) -> list[tuple[date, date]]:
    """Fatias de mês civil cobrindo ``[desde, ate]``."""
    fatias = []
    inicio = desde
    while inicio <= ate:
        prox = (inicio.replace(day=1) + timedelta(days=32)).replace(day=1)
        fim = min(prox - timedelta(days=1), ate)
        fatias.append((inicio, fim))
        inicio = fim + timedelta(days=1)
    return fatias


_JS_STR = r"'((?:[^'\\]|\\.)*)'"
_RE_EDIT = re.compile(
    r"d\.(c_\d+) = new HTML(?:Edit|Memo)\('PTP', \d+, \d+, \d+, \d+, \d+, \d+, "
    + _JS_STR
    + ", "
    + _JS_STR
    + r"\);"
)
_RE_HIDDEN = re.compile(r"d\.(c_\d+) = new HTMLHidden\('PTP', \d+, \d+, " + _JS_STR + r"\);")
_RE_CAMPO = re.compile(r"d\.(c_\d+)\.field = '([^']*)';")


def _js(s: str) -> str:
    return re.sub(r"\\(.)", lambda m: {"n": "\n", "t": "\t", "r": ""}.get(m[1], m[1]), s)


def campos_do_detalhe(html: str) -> dict[str, str]:
    """Lê os campos da página de detalhe: ``{nome_do_campo: valor}``."""
    nomes = dict(_RE_CAMPO.findall(html))
    campos: dict[str, str] = {}
    for comp, _rotulo, val in _RE_EDIT.findall(html):
        if comp in nomes:
            campos[nomes[comp]] = _js(val)
    for comp, val in _RE_HIDDEN.findall(html):
        if comp in nomes:
            campos.setdefault(nomes[comp], _js(val))
    return campos


# --------------------------------------------------------------------- fonte


@dataclass
class FontePortalSolar:
    """Empenhos de todos os órgãos do Município no portal da Solar."""

    nova_sessao: Callable[[], Sessao] = SessaoHttp
    nome: str = "Solar"
    janela_inicial_dias: int = 7
    _sessao_detalhe: Sessao | None = field(default=None, init=False, repr=False)

    # ------------------------------------------------------------------ lista

    def _exportar_mes(self, ini: date, fim: date) -> list[dict[str, Any]]:
        s = self.nova_sessao()
        q = f"sys=PTP&action=openform&formID={FORM_EMPENHOS}&{CONEXAO}"
        s.get(f"{BASE}/form.jsp?{q}")
        s.get(f"{BASE}/openform.do?{q}")
        base = {
            "action": "executeRule",
            "pType": "2",
            "sys": "PTP",
            "formID": FORM_EMPENHOS,
            "parentRID": "-1",
        }
        p_vazio = {f"P_{i}": "" for i in range(25)}
        s.post(
            f"{BASE}/executeRule.do",
            {**base, "ruleName": REGRA_AO_ENTRAR, **p_vazio, "P_23": NUMEROTC},
        )
        s.post(
            f"{BASE}/executeRule.do",
            {
                **base,
                "ruleName": REGRA_FILTRO,
                **p_vazio,
                "P_0": f"{ini:%d/%m/%Y}",
                "P_1": f"{fim:%d/%m/%Y}",
                "P_6": "P",
            },
        )
        s.get(
            f"{BASE}/navigate.do?sys=PTP&formID={FORM_EMPENHOS}&componentID={COMPONENTE_GRADE}"
            "&action=navigate&param=first&inner=true&gt=0"
        )
        corpo = s.get(
            f"{BASE}/WFRGridExport?sys=PTP&formID={GRADE_EMPENHOS}&type=JSON"
            f"&formGUID={GUID_GRADE_EMPENHOS}"
        )
        try:
            linhas = json.loads(decodificar(corpo))["data"]["result"]
        except (ValueError, KeyError, TypeError) as e:
            raise ErroDeFonte(f"exportação de empenhos {ini}..{fim} não veio em JSON") from e
        if not isinstance(linhas, list):
            raise ErroDeFonte("exportação de empenhos sem lista de resultados")
        return linhas

    def _gasto_da_linha(self, linha: dict[str, Any]) -> Gasto:
        chave = _texto(linha.get("CHAVE"))
        if not re.fullmatch(r"[A-Z]-\d+", chave):
            raise ErroDeFonte(f"empenho sem chave válida: {chave!r}")
        return Gasto(
            id=f"solar:empenho:{chave}",
            fase=Fase.EMPENHO,
            orgao=_texto(linha.get("ORG_NOME")),
            fornecedor_nome=nome_limpo(_texto(linha.get("PES_NOME"))),
            fornecedor_documento="",
            valor=valor(_texto(linha.get("VALORCHAR"))),
            objeto=_texto(linha.get("EMP_HISTORICO")),
            data=data_br(_texto(linha.get("Data"))),
            fonte_nome=FONTE_NOME,
            fonte_url=link_detalhe(chave),
            detalhes={
                "chave": chave,
                "numero_empenho": _texto(linha.get("NUMERO_DESPESA")),
                "natureza": _texto(linha.get("CAT_NOME")),
                "tipo_nota": _texto(linha.get("Tipo_Nota")),
            },
        )

    # ------------------------------------------------------------------ Fonte

    def buscar(self, desde: date, ate: date) -> list[Gasto]:
        gastos: dict[str, Gasto] = {}
        for ini, fim in meses(desde, ate):
            linhas = self._exportar_mes(ini, fim)
            log.info("Solar: %d empenhos entre %s e %s", len(linhas), ini, fim)
            for linha in linhas:
                g = self._gasto_da_linha(linha)
                if ini <= g.data <= fim:
                    gastos[g.id] = g
        return sorted(gastos.values(), key=lambda g: (g.data, g.id))

    def conferir(self, gasto: Gasto) -> Gasto | None:
        chave = gasto.detalhes.get("chave", "")
        if not re.fullmatch(r"[A-Z]-\d+", chave):
            raise ErroDeFonte(f"chave inválida: {chave!r}")
        if self._sessao_detalhe is None:
            self._sessao_detalhe = self.nova_sessao()
        s = self._sessao_detalhe
        q = link_detalhe(chave).split("?", 1)[1]
        s.get(f"{BASE}/form.jsp?{q}")
        c = campos_do_detalhe(decodificar(s.get(f"{BASE}/openform.do?{q}")))
        if c.get("CHAVE") != chave or not c.get("NUMERO_DESPESA"):
            return None
        tipo_doc = c.get("DOC", "").strip().upper()
        if tipo_doc not in ("CNPJ", "CPF"):
            raise ErroDeFonte(f"{chave}: tipo de documento desconhecido {tipo_doc!r}")
        documento = c.get("DOCUMENTO", "") if tipo_doc == "CNPJ" else ""  # CPF nunca é guardado
        processo = " ".join(p for p in (_texto(c.get("TIM_NOME")), _texto(c.get("LIC"))) if p)
        return Gasto(
            id=gasto.id,
            fase=Fase.EMPENHO,
            orgao=_texto(c.get("ORG_NOME")),
            fornecedor_nome=nome_limpo(_texto(c.get("PES_NOME"))),
            fornecedor_documento="".join(ch for ch in documento if ch.isdigit()),
            valor=valor(c.get("VALORCHAR", "")),
            objeto=_texto(c.get("EMP_HISTORICO")),
            data=data_br(c.get("Data", "")),
            fonte_nome=FONTE_NOME,
            fonte_url=gasto.fonte_url,
            detalhes={
                **gasto.detalhes,
                "tipo_documento": tipo_doc,
                "processo": processo,
                "contrato": _texto(c.get("NUM_CONTRATO")),
                "fonte_recurso": _texto(c.get("FONTERECURSO")),
                "natureza": _texto(c.get("CAT_NOME")) or gasto.detalhes.get("natureza", ""),
            },
        )
