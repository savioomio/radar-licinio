"""Linha de comando: ``radar-licinio rodar`` e ``radar-licinio estado``."""

from __future__ import annotations

import argparse
import logging
import socket
import sys
import time
from datetime import date
from logging.handlers import RotatingFileHandler

from radar_licinio import __version__
from radar_licinio.config import Config
from radar_licinio.estado import Estado
from radar_licinio.fontes.base import Fonte
from radar_licinio.fontes.pncp import FontePNCP
from radar_licinio.fontes.solar import FontePortalSolar
from radar_licinio.rodar import executar

log = logging.getLogger("radar_licinio")


def _configurar_log(cfg: Config, verboso: bool) -> None:
    cfg.dados.mkdir(parents=True, exist_ok=True)
    fmt = logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s")
    arquivo = RotatingFileHandler(cfg.log, maxBytes=1_000_000, backupCount=3, encoding="utf-8")
    arquivo.setFormatter(fmt)
    tela = logging.StreamHandler(sys.stderr)
    tela.setFormatter(fmt)
    raiz = logging.getLogger()
    raiz.handlers[:] = [arquivo, tela]
    raiz.setLevel(logging.DEBUG if verboso else logging.INFO)


def esperar_rede(host: str, limite_s: float) -> bool:
    """Espera o DNS resolver ``host``: ao ligar o Mac a rede demora a subir."""
    fim = time.monotonic() + limite_s
    while True:
        try:
            socket.getaddrinfo(host, 443)
            return True
        except OSError:
            if time.monotonic() >= fim:
                return False
            time.sleep(5)


def fontes(cfg: Config, nomes: list[str] | None) -> list[Fonte]:
    todas: list[Fonte] = [FontePNCP(codigo_ibge=cfg.codigo_ibge), FontePortalSolar()]
    if not nomes:
        return todas
    escolhidas = [f for f in todas if f.nome.lower() in {n.lower() for n in nomes}]
    if len(escolhidas) != len(set(nomes)):
        raise SystemExit(f"fonte desconhecida; use: {', '.join(f.nome for f in todas)}")
    return escolhidas


def _cmd_rodar(args: argparse.Namespace, cfg: Config) -> int:
    if args.esperar_rede and not esperar_rede("pncp.gov.br", args.esperar_rede):
        log.error("sem rede depois de %ss; tentando na próxima execução", args.esperar_rede)
        return 75  # EX_TEMPFAIL
    codigo = 0
    estado = Estado(cfg.banco)
    try:
        for fonte in fontes(cfg, args.fonte):
            try:
                r = executar(
                    cfg,
                    fonte,
                    estado,
                    hoje=date.today(),  # noqa: DTZ011 - data civil local é a intenção
                    desde=args.desde,
                    ate=args.ate,
                    seco=args.seco,
                )
            except Exception:
                # Uma fonte fora do ar não impede a outra; a janela dela não avança.
                log.exception("fonte %s falhou", fonte.nome)
                codigo = 1
                continue
            log.info(
                "%s, janela %s a %s: %d encontrados, %d já conhecidos, %d posts novos,"
                " %d de pessoa física (sem post), %d divergentes, %d inválidos",
                fonte.nome,
                r.desde,
                r.ate,
                r.encontrados,
                r.ja_conhecidos,
                len(r.gerados),
                r.pessoa_fisica,
                len(r.divergentes),
                len(r.invalidos),
            )
    finally:
        estado.fechar()
    log.info("posts em %s", cfg.saida)
    return codigo


def _cmd_estado(cfg: Config) -> int:
    estado = Estado(cfg.banco)
    try:
        total, publicados = estado.contagem()
        pessoas = estado.contagem_pessoa_fisica()
        ultimas = {f: estado.ultima_execucao_ok(f) for f in ("PNCP", "Solar")}
    finally:
        estado.fechar()
    print(f"posts gerados: {total}  publicados: {publicados}  pessoa física (sem post): {pessoas}")
    for f, u in ultimas.items():
        print(f"última execução ok de {f} até: {u}")
    print(f"posts: {cfg.saida}")
    print(f"dados: {cfg.dados}")
    return 0


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="radar-licinio", description=__doc__)
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    p.add_argument("-v", "--verboso", action="store_true")
    sub = p.add_subparsers(dest="comando", required=True)

    r = sub.add_parser("rodar", help="busca gastos novos, confere e gera os posts")
    r.add_argument("--desde", type=date.fromisoformat, help="AAAA-MM-DD (padrão: automático)")
    r.add_argument("--ate", type=date.fromisoformat, help="AAAA-MM-DD (padrão: hoje)")
    r.add_argument("--seco", action="store_true", help="só mostra, não gera nem registra")
    r.add_argument("--fonte", action="append", help="só esta fonte (PNCP ou Solar); pode repetir")
    r.add_argument(
        "--esperar-rede", type=float, default=0, metavar="SEG", help="espera a rede subir"
    )
    sub.add_parser("estado", help="mostra o que já foi gerado e publicado")

    args = p.parse_args(argv)
    cfg = Config.do_ambiente()
    _configurar_log(cfg, args.verboso)
    if args.comando == "rodar":
        return _cmd_rodar(args, cfg)
    return _cmd_estado(cfg)


if __name__ == "__main__":
    raise SystemExit(main())
