"""Fonte PNCP: Portal Nacional de Contratações Públicas (Lei 14.133/2021).

API pública, sem chave: https://pncp.gov.br/api/consulta/swagger-ui/index.html

O que se aproveita daqui é o **resultado homologado** de cada contratação:
fornecedor vencedor, valor homologado e objeto. É a fase ``CONTRATACAO``,
não o empenho nem o pagamento. Detalhes e validação em
``docs/fontes-de-dados.md``.

Regras (ver ADR 0005):

- Lista as contratações **atualizadas** na janela (não só as publicadas),
  porque o resultado costuma entrar semanas depois do edital.
- Só considera órgãos da esfera municipal do município (``esferaId == "M"``).
- Uma contratação só vira gasto quando **nenhum item está "Em andamento"**:
  antes disso o total ainda pode mudar.
- Resultado cancelado (``dataCancelamento``) é ignorado.
- Um gasto por par (contratação, fornecedor), somando os itens que ele venceu.
"""

from __future__ import annotations

import logging
import re
from collections import defaultdict
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal
from typing import Any

from radar_licinio.fontes.base import ErroDeFonte
from radar_licinio.http import ObterJson, obter_json
from radar_licinio.modelo import Fase, Gasto

log = logging.getLogger(__name__)

API = "https://pncp.gov.br/api"
SITE = "https://pncp.gov.br/app/editais"

# Tabela de domínio "Modalidade de Contratação" do PNCP (manual de integração).
MODALIDADES = range(1, 15)
JANELA_MAXIMA = timedelta(days=364)  # a API recusa período maior que 365 dias
TAMANHO_PAGINA = 50
ITEM_EM_ANDAMENTO = 1


def _texto(valor: object) -> str:
    """Normaliza espaços e quebras de linha de um campo de texto."""
    return re.sub(r"\s+", " ", str(valor or "")).strip()


def _janelas(desde: date, ate: date) -> list[tuple[date, date]]:
    janelas = []
    inicio = desde
    while inicio <= ate:
        fim = min(inicio + JANELA_MAXIMA, ate)
        janelas.append((inicio, fim))
        inicio = fim + timedelta(days=1)
    return janelas


@dataclass
class FontePNCP:
    """Contratações homologadas dos órgãos municipais de um município."""

    codigo_ibge: str
    obter: ObterJson = obter_json
    nome: str = "PNCP"

    # ------------------------------------------------------------------ lista

    def _contratacoes(self, desde: date, ate: date) -> list[dict[str, Any]]:
        vistas: dict[str, dict[str, Any]] = {}
        for ini, fim in _janelas(desde, ate):
            for modalidade in MODALIDADES:
                pagina = 1
                while True:
                    url = (
                        f"{API}/consulta/v1/contratacoes/atualizacao"
                        f"?dataInicial={ini:%Y%m%d}&dataFinal={fim:%Y%m%d}"
                        f"&codigoModalidadeContratacao={modalidade}"
                        f"&codigoMunicipioIbge={self.codigo_ibge}"
                        f"&pagina={pagina}&tamanhoPagina={TAMANHO_PAGINA}"
                    )
                    resp = self.obter(url)
                    if not resp:
                        break
                    for c in resp.get("data", []):
                        if c.get("orgaoEntidade", {}).get("esferaId") == "M":
                            vistas[c["numeroControlePNCP"]] = c
                    if pagina >= int(resp.get("totalPaginas") or 1):
                        break
                    pagina += 1
        return list(vistas.values())

    def _itens(self, cnpj: str, ano: int, seq: int) -> list[dict[str, Any]]:
        itens: list[dict[str, Any]] = []
        pagina = 1
        while True:
            url = (
                f"{API}/pncp/v1/orgaos/{cnpj}/compras/{ano}/{seq}/itens"
                f"?pagina={pagina}&tamanhoPagina={TAMANHO_PAGINA}"
            )
            lote = self.obter(url) or []
            itens.extend(lote)
            if len(lote) < TAMANHO_PAGINA:
                return itens
            pagina += 1

    def _resultados(self, cnpj: str, ano: int, seq: int, item: int) -> list[dict[str, Any]]:
        url = f"{API}/pncp/v1/orgaos/{cnpj}/compras/{ano}/{seq}/itens/{item}/resultados"
        return list(self.obter(url) or [])

    # ---------------------------------------------------------------- converte

    def _gastos_da_contratacao(self, c: dict[str, Any]) -> list[Gasto]:
        cnpj = c["orgaoEntidade"]["cnpj"]
        ano, seq = int(c["anoCompra"]), int(c["sequencialCompra"])
        itens = self._itens(cnpj, ano, seq)
        if not itens:
            return []
        if any(i.get("situacaoCompraItem") == ITEM_EM_ANDAMENTO for i in itens):
            log.debug("%s ainda tem item em andamento", c["numeroControlePNCP"])
            return []

        por_fornecedor: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for item in itens:
            if not item.get("temResultado"):
                continue
            for r in self._resultados(cnpj, ano, seq, int(item["numeroItem"])):
                if r.get("dataCancelamento"):
                    continue
                por_fornecedor[str(r["niFornecedor"])].append(r)

        gastos = []
        for ni, resultados in sorted(por_fornecedor.items()):
            valor = sum((Decimal(str(r["valorTotalHomologado"])) for r in resultados), Decimal(0))
            if valor <= 0:
                continue
            nomes = {_texto(r["nomeRazaoSocialFornecedor"]) for r in resultados}
            if len(nomes) != 1:
                raise ErroDeFonte(f"{c['numeroControlePNCP']}: fornecedor {ni} com nomes {nomes}")
            data_resultado = max(date.fromisoformat(r["dataResultado"][:10]) for r in resultados)
            gastos.append(
                Gasto(
                    id=f"pncp:{c['numeroControlePNCP']}:{ni}",
                    fase=Fase.CONTRATACAO,
                    orgao=_texto(c["orgaoEntidade"]["razaoSocial"]),
                    fornecedor_nome=nomes.pop(),
                    fornecedor_documento=ni,
                    valor=valor,
                    objeto=_texto(c["objetoCompra"]),
                    data=data_resultado,
                    fonte_nome="PNCP (Portal Nacional de Contratações Públicas)",
                    fonte_url=f"{SITE}/{cnpj}/{ano}/{seq}",
                    detalhes={
                        "orgao_cnpj": cnpj,
                        "tipo_documento": "CPF" if len(ni) == 11 else "CNPJ",
                        "modalidade": _texto(c.get("modalidadeNome")),
                        "processo": _texto(c.get("processo")),
                        "controle_pncp": c["numeroControlePNCP"],
                        "itens": str(len(resultados)),
                    },
                )
            )
        return gastos

    # ------------------------------------------------------------------ Fonte

    def buscar(self, desde: date, ate: date) -> list[Gasto]:
        gastos: list[Gasto] = []
        contratacoes = self._contratacoes(desde, ate)
        log.info("PNCP: %d contratações atualizadas entre %s e %s", len(contratacoes), desde, ate)
        for c in contratacoes:
            gastos.extend(self._gastos_da_contratacao(c))
        return sorted(gastos, key=lambda g: (g.data, g.id))

    def conferir(self, gasto: Gasto) -> Gasto | None:
        controle = gasto.detalhes.get("controle_pncp", "")
        m = re.fullmatch(r"(\d{14})-\d+-(\d+)/(\d{4})", controle)
        if not m:
            raise ErroDeFonte(f"número de controle PNCP inválido: {controle!r}")
        cnpj, seq, ano = m.group(1), int(m.group(2)), int(m.group(3))
        c = self.obter(f"{API}/consulta/v1/orgaos/{cnpj}/compras/{ano}/{seq}")
        if not c:
            return None
        for g in self._gastos_da_contratacao(c):
            if g.id == gasto.id:
                return g
        return None
