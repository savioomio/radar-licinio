import json
from dataclasses import dataclass, field, replace
from datetime import date, timedelta
from decimal import Decimal

import pytest

from radar_licinio.config import Config
from radar_licinio.estado import Estado
from radar_licinio.modelo import Gasto
from radar_licinio.rodar import executar, janela
from tests.conftest import gasto_exemplo

HOJE = date(2026, 12, 10)


@dataclass
class FonteFalsa:
    gastos: list[Gasto]
    na_conferencia: dict[str, Gasto | None] = field(default_factory=dict)
    nome: str = "falsa"
    pedidos: list[tuple[date, date]] = field(default_factory=list)

    def buscar(self, desde: date, ate: date) -> list[Gasto]:
        self.pedidos.append((desde, ate))
        return list(self.gastos)

    def conferir(self, gasto: Gasto) -> Gasto | None:
        return self.na_conferencia.get(gasto.id, gasto)


def test_gera_post_e_nao_repete(cfg: Config) -> None:
    g = gasto_exemplo()
    fonte = FonteFalsa([g])
    estado = Estado(cfg.banco)

    r1 = executar(cfg, fonte, estado, HOJE)
    r2 = executar(cfg, fonte, estado, HOJE)

    assert r1.gerados == [g.id]
    assert r2.gerados == []
    assert r2.ja_conhecidos == 1
    [pasta] = list(cfg.saida.iterdir())
    assert (pasta / "post.png").is_file()
    assert "R$ 974.460,84" in (pasta / "legenda.txt").read_text(encoding="utf-8")
    dados = json.loads((pasta / "gasto.json").read_text(encoding="utf-8"))
    assert dados["valor"] == "974460.84"
    assert estado.pendentes_de_publicacao() == [(g.id, str(pasta))]


def test_divergencia_na_conferencia_nao_publica_nem_registra(cfg: Config) -> None:
    g = gasto_exemplo()
    fonte = FonteFalsa([g], na_conferencia={g.id: replace(g, valor=Decimal("1"))})
    estado = Estado(cfg.banco)

    r = executar(cfg, fonte, estado, HOJE)

    assert r.gerados == []
    assert r.divergentes == [g.id]
    assert not estado.conhecido(g.id)
    assert not cfg.saida.exists()


def test_gasto_sumido_na_conferencia_nao_publica(cfg: Config) -> None:
    g = gasto_exemplo()
    r = executar(cfg, FonteFalsa([g], na_conferencia={g.id: None}), Estado(cfg.banco), HOJE)
    assert r.divergentes == [g.id]


@pytest.mark.parametrize(
    "mudanca",
    [
        {"valor": Decimal("0")},
        {"data": HOJE + timedelta(days=1)},
        {"fonte_url": "http://pncp.gov.br/x"},
    ],
)
def test_gasto_implausivel_e_barrado(cfg: Config, mudanca: dict[str, object]) -> None:
    g = gasto_exemplo(**mudanca)
    r = executar(cfg, FonteFalsa([g]), Estado(cfg.banco), HOJE)
    assert r.invalidos == [g.id]
    assert r.gerados == []


def test_modo_seco_nao_grava_nada(cfg: Config) -> None:
    estado = Estado(cfg.banco)
    r = executar(cfg, FonteFalsa([gasto_exemplo()]), estado, HOJE, seco=True)
    assert len(r.gerados) == 1
    assert estado.contagem() == (0, 0)
    assert estado.ultima_execucao_ok() is None


def test_janela_primeira_vez_e_depois_com_sobreposicao(cfg: Config) -> None:
    estado = Estado(cfg.banco)
    fonte = FonteFalsa([])
    assert janela(cfg, estado, HOJE, fonte) == (HOJE - timedelta(days=365), HOJE)
    executar(cfg, fonte, estado, HOJE)
    depois = HOJE + timedelta(days=3)
    assert janela(cfg, estado, depois, fonte) == (HOJE - timedelta(days=7), depois)


def test_janela_e_por_fonte_e_respeita_limite_inicial(cfg: Config) -> None:
    estado = Estado(cfg.banco)
    executar(cfg, FonteFalsa([]), estado, HOJE)

    @dataclass
    class Curta(FonteFalsa):
        nome: str = "curta"
        janela_inicial_dias: int = 7

    assert janela(cfg, estado, HOJE, Curta([])) == (HOJE - timedelta(days=7), HOJE)


def test_pessoa_fisica_nao_vira_post_e_nao_guarda_nome(cfg: Config) -> None:
    g = gasto_exemplo(fornecedor_nome="FULANA DE TAL", fornecedor_documento="", detalhes={})
    conferido = replace(g, detalhes={"tipo_documento": "CPF", "natureza": "AUXÍLIO"})
    estado = Estado(cfg.banco)

    r = executar(cfg, FonteFalsa([g], na_conferencia={g.id: conferido}), estado, HOJE)

    assert r.gerados == []
    assert r.pessoa_fisica == 1
    assert estado.conhecido(g.id)
    assert estado.contagem() == (0, 0)
    assert estado.contagem_pessoa_fisica() == 1
    assert not cfg.saida.exists()
    assert b"FULANA" not in cfg.banco.read_bytes()


def test_post_usa_dados_conferidos_e_cnpj_do_detalhe(cfg: Config) -> None:
    g = gasto_exemplo(fornecedor_documento="", detalhes={})
    conferido = replace(
        g, fornecedor_documento="47298698000137", detalhes={"tipo_documento": "CNPJ"}
    )
    executar(cfg, FonteFalsa([g], na_conferencia={g.id: conferido}), Estado(cfg.banco), HOJE)
    [pasta] = list(cfg.saida.iterdir())
    assert "47.298.698/0001-37" in (pasta / "legenda.txt").read_text(encoding="utf-8")


def test_erro_da_fonte_fica_registrado_e_nao_avanca_janela(cfg: Config) -> None:
    class Quebrada(FonteFalsa):
        def buscar(self, desde: date, ate: date) -> list[Gasto]:
            raise RuntimeError("fora do ar")

    estado = Estado(cfg.banco)
    with pytest.raises(RuntimeError):
        executar(cfg, Quebrada([]), estado, HOJE)
    assert estado.ultima_execucao_ok() is None


def test_registrar_publicado_so_uma_vez(cfg: Config) -> None:
    estado = Estado(cfg.banco)
    g = gasto_exemplo()
    executar(cfg, FonteFalsa([g]), estado, HOJE)
    estado.registrar_publicado(g.id, "instagram", "https://www.instagram.com/p/x")
    assert estado.contagem() == (1, 1)
    with pytest.raises(RuntimeError):
        estado.registrar_publicado(g.id, "instagram", "https://www.instagram.com/p/x")
