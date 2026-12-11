"""O ciclo completo: buscar, conferir, gerar e registrar.

Ordem de segurança de cada gasto novo:

1. Validação básica (valor positivo, data plausível, link HTTPS).
2. **Conferência**: consulta a fonte de novo só para aquele gasto e exige
   que fornecedor, documento, valor, objeto e data sejam idênticos.
3. Só então gera o post e registra no estado.

Um gasto que falha na conferência não é registrado: volta a ser tentado na
próxima execução e fica no log como divergente.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import date, timedelta
from decimal import Decimal

from radar_licinio.config import Config
from radar_licinio.estado import Estado
from radar_licinio.fontes.base import Fonte
from radar_licinio.modelo import Gasto
from radar_licinio.publicar import local

log = logging.getLogger(__name__)

DATA_MINIMA = date(2000, 1, 1)


@dataclass
class Resumo:
    desde: date
    ate: date
    encontrados: int = 0
    ja_conhecidos: int = 0
    gerados: list[str] = field(default_factory=list)
    divergentes: list[str] = field(default_factory=list)
    invalidos: list[str] = field(default_factory=list)


def janela(cfg: Config, estado: Estado, hoje: date) -> tuple[date, date]:
    ultima = estado.ultima_execucao_ok()
    if ultima is None:
        return hoje - timedelta(days=cfg.primeira_janela_dias), hoje
    return min(ultima, hoje) - timedelta(days=cfg.sobreposicao_dias), hoje


def problemas(gasto: Gasto, hoje: date) -> list[str]:
    erros = []
    if gasto.valor <= Decimal(0):
        erros.append("valor não positivo")
    if not DATA_MINIMA <= gasto.data <= hoje:
        erros.append(f"data fora do intervalo plausível: {gasto.data}")
    if not gasto.fonte_url.startswith("https://"):
        erros.append("link da fonte sem HTTPS")
    return erros


def executar(
    cfg: Config,
    fonte: Fonte,
    estado: Estado,
    hoje: date,
    desde: date | None = None,
    ate: date | None = None,
    seco: bool = False,
) -> Resumo:
    ini, fim = janela(cfg, estado, hoje)
    ini, fim = desde or ini, ate or fim
    resumo = Resumo(desde=ini, ate=fim)
    execucao = None if seco else estado.iniciar_execucao(ini, fim)
    try:
        gastos = fonte.buscar(ini, fim)
        resumo.encontrados = len(gastos)
        for g in gastos:
            if estado.conhecido(g.id):
                resumo.ja_conhecidos += 1
                continue
            erros = problemas(g, hoje)
            if erros:
                log.warning("gasto %s inválido: %s", g.id, "; ".join(erros))
                resumo.invalidos.append(g.id)
                continue
            conferido = fonte.conferir(g)
            if conferido is None or conferido.campos_conferidos() != g.campos_conferidos():
                log.warning("gasto %s divergiu na conferência; fica para a próxima", g.id)
                resumo.divergentes.append(g.id)
                continue
            if seco:
                resumo.gerados.append(g.id)
                continue
            pasta = local.gerar(g, cfg.saida)
            estado.registrar_gerado(g, pasta)
            resumo.gerados.append(g.id)
            log.info("post gerado: %s", pasta)
    except Exception as e:
        if execucao is not None:
            estado.concluir_execucao(execucao, len(resumo.gerados), erro=repr(e))
        raise
    if execucao is not None:
        estado.concluir_execucao(execucao, len(resumo.gerados))
    return resumo
