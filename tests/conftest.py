"""Dados sintéticos no formato real do PNCP.

Os nomes e documentos abaixo são inventados. CNPJ do órgão é o do Município
de Licínio de Almeida (dado público, usado na configuração do projeto).
"""

from __future__ import annotations

import copy
import re
from datetime import date
from decimal import Decimal
from typing import Any

import pytest

from radar_licinio.config import Config
from radar_licinio.modelo import Fase, Gasto

CNPJ_PREFEITURA = "14108286000138"


def compra(seq: int, *, esfera: str = "M", objeto: str = "Pavimentação de ruas") -> dict[str, Any]:
    return {
        "numeroControlePNCP": f"{CNPJ_PREFEITURA}-1-{seq:06d}/2026",
        "anoCompra": 2026,
        "sequencialCompra": seq,
        "orgaoEntidade": {
            "cnpj": CNPJ_PREFEITURA,
            "esferaId": esfera,
            "razaoSocial": "MUNICIPIO DE LICINIO DE ALMEIDA",
        },
        "objetoCompra": f"  {objeto}\n com   espaços extras ",
        "modalidadeNome": "Concorrência - Eletrônica",
        "processo": f"{seq:03d}/2026",
    }


def item(n: int, situacao: int = 2, tem_resultado: bool = True) -> dict[str, Any]:
    return {"numeroItem": n, "situacaoCompraItem": situacao, "temResultado": tem_resultado}


def resultado(
    n: int, ni: str, nome: str, valor: str, data: str = "2026-06-30", cancelado: bool = False
) -> dict[str, Any]:
    return {
        "numeroItem": n,
        "niFornecedor": ni,
        "nomeRazaoSocialFornecedor": nome,
        "valorTotalHomologado": Decimal(valor),
        "dataResultado": data,
        "dataCancelamento": "2026-07-01T10:00:00" if cancelado else None,
    }


class ApiFalsa:
    """Responde URLs do PNCP a partir de um dicionário de compras."""

    def __init__(self) -> None:
        self.compras: dict[int, dict[str, Any]] = {}
        self.itens: dict[int, list[dict[str, Any]]] = {}
        self.resultados: dict[tuple[int, int], list[dict[str, Any]]] = {}
        self.chamadas: list[str] = []
        self.modalidade_com_dados = 4

    def __call__(self, url: str) -> Any:
        self.chamadas.append(url)
        if "/contratacoes/atualizacao" in url:
            mod = int(re.search(r"codigoModalidadeContratacao=(\d+)", url).group(1))  # type: ignore[union-attr]
            if mod != self.modalidade_com_dados or not self.compras:
                return None
            pagina = int(re.search(r"pagina=(\d+)", url).group(1))  # type: ignore[union-attr]
            todas = list(self.compras.values())
            fatia = todas[(pagina - 1) * 2 : pagina * 2]  # página de 2 para testar paginação
            return {
                "data": copy.deepcopy(fatia),
                "totalPaginas": (len(todas) + 1) // 2,
                "totalRegistros": len(todas),
            }
        m = re.search(r"/compras/2026/(\d+)/itens/(\d+)/resultados$", url)
        if m:
            return copy.deepcopy(self.resultados.get((int(m.group(1)), int(m.group(2))), []))
        m = re.search(r"/compras/2026/(\d+)/itens\?pagina=(\d+)", url)
        if m:
            return copy.deepcopy(self.itens.get(int(m.group(1)), [])) if m.group(2) == "1" else []
        m = re.search(r"/consulta/v1/orgaos/\d+/compras/2026/(\d+)$", url)
        if m:
            return copy.deepcopy(self.compras.get(int(m.group(1))))
        raise AssertionError(f"URL inesperada: {url}")


@pytest.fixture
def api() -> ApiFalsa:
    return ApiFalsa()


@pytest.fixture
def cfg(tmp_path: Any) -> Config:
    return Config(
        dados=tmp_path / "dados",
        saida=tmp_path / "posts",
        codigo_ibge="2919405",
        primeira_janela_dias=365,
        sobreposicao_dias=7,
    )


def gasto_exemplo(**mudancas: Any) -> Gasto:
    base: dict[str, Any] = {
        "id": "pncp:14108286000138-1-000008/2026:11222333000144",
        "fase": Fase.CONTRATACAO,
        "orgao": "MUNICIPIO DE LICINIO DE ALMEIDA",
        "fornecedor_nome": "CONSTRUTORA EXEMPLO LTDA",
        "fornecedor_documento": "11222333000144",
        "valor": Decimal("974460.84"),
        "objeto": "Pavimentação em paralelepípedo de ruas da sede",
        "data": date(2026, 6, 30),
        "fonte_nome": "PNCP (Portal Nacional de Contratações Públicas)",
        "fonte_url": "https://pncp.gov.br/app/editais/14108286000138/2026/8",
        "detalhes": {
            "orgao_cnpj": CNPJ_PREFEITURA,
            "modalidade": "Concorrência - Eletrônica",
            "processo": "008/2026",
            "controle_pncp": "14108286000138-1-000008/2026",
        },
    }
    base.update(mudancas)
    return Gasto(**base)
