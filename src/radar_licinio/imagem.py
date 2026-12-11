"""Imagem do post (1080 x 1350, formato 4:5 do feed do Instagram).

Layout fixo e sóbrio: fase, valor em destaque, fornecedor, objeto, data e
fonte. O objeto longo é cortado com reticências na imagem; a legenda traz o
texto completo.
"""

from __future__ import annotations

import os
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from radar_licinio.formatar import brl, data_curta, documento
from radar_licinio.modelo import Gasto
from radar_licinio.post import MUNICIPIO, ROTULO_DATA, ROTULO_FASE, VERBO, nome_orgao

LARGURA, ALTURA = 1080, 1350
MARGEM = 80
FUNDO = (250, 249, 246)
TINTA = (24, 24, 27)
SUAVE = (95, 95, 105)
DESTAQUE = (22, 101, 52)

Fonte = ImageFont.FreeTypeFont | ImageFont.ImageFont

_CANDIDATAS_REGULAR = (
    "/System/Library/Fonts/Supplemental/Arial.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
)
_CANDIDATAS_NEGRITO = (
    "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
)


def _fonte(tamanho: int, negrito: bool = False) -> Fonte:
    var = "RADAR_FONTE_NEGRITO" if negrito else "RADAR_FONTE"
    candidatas = [os.environ.get(var, "")]
    candidatas += _CANDIDATAS_NEGRITO if negrito else _CANDIDATAS_REGULAR
    for caminho in candidatas:
        if caminho and Path(caminho).is_file():
            return ImageFont.truetype(caminho, tamanho)
    return ImageFont.load_default(size=tamanho)


def _quebrar(texto: str, fonte: Fonte, largura: int, max_linhas: int) -> list[str]:
    """Quebra ``texto`` em linhas que cabem em ``largura`` pixels."""
    palavras = texto.split()
    linhas: list[str] = []
    atual = ""
    for p in palavras:
        tentativa = f"{atual} {p}".strip()
        if fonte.getlength(tentativa) <= largura:
            atual = tentativa
            continue
        if atual:
            linhas.append(atual)
        atual = p
    if atual:
        linhas.append(atual)
    if len(linhas) > max_linhas:
        linhas = linhas[:max_linhas]
        ultima = linhas[-1]
        while ultima and fonte.getlength(ultima + "…") > largura:
            ultima = ultima.rsplit(" ", 1)[0] if " " in ultima else ultima[:-1]
        linhas[-1] = ultima.rstrip(",.;:") + "…"
    return linhas


def renderizar(gasto: Gasto, destino: Path) -> Path:
    img = Image.new("RGB", (LARGURA, ALTURA), FUNDO)
    d = ImageDraw.Draw(img)
    util = LARGURA - 2 * MARGEM
    y = MARGEM

    f_topo = _fonte(30, negrito=True)
    d.text(
        (MARGEM, y),
        f"RADAR LICÍNIO · {ROTULO_FASE[gasto.fase].upper()}",
        font=f_topo,
        fill=DESTAQUE,
    )
    y += 70

    f_orgao = _fonte(38)
    for linha in _quebrar(f"{nome_orgao(gasto)} {VERBO[gasto.fase]}", f_orgao, util, 2):
        d.text((MARGEM, y), linha, font=f_orgao, fill=SUAVE)
        y += 50
    y += 20

    valor = brl(gasto.valor)
    tamanho = 120
    f_valor = _fonte(tamanho, negrito=True)
    while f_valor.getlength(valor) > util and tamanho > 60:
        tamanho -= 6
        f_valor = _fonte(tamanho, negrito=True)
    d.text((MARGEM, y), valor, font=f_valor, fill=TINTA)
    y += tamanho + 50

    f_rotulo = _fonte(30, negrito=True)
    f_corpo = _fonte(42)
    d.text((MARGEM, y), "FORNECEDOR", font=f_rotulo, fill=SUAVE)
    y += 44
    for linha in _quebrar(gasto.fornecedor_nome, _fonte(46, negrito=True), util, 3):
        d.text((MARGEM, y), linha, font=_fonte(46, negrito=True), fill=TINTA)
        y += 58
    if gasto.fornecedor_documento:
        d.text((MARGEM, y), documento(gasto.fornecedor_documento), font=_fonte(32), fill=SUAVE)
        y += 70
    else:
        y += 20

    d.text((MARGEM, y), "OBJETO", font=f_rotulo, fill=SUAVE)
    y += 44
    rodape_y = ALTURA - MARGEM - 140
    max_linhas = max(1, (rodape_y - 30 - y) // 54)
    for linha in _quebrar(gasto.objeto, f_corpo, util, max_linhas):
        d.text((MARGEM, y), linha, font=f_corpo, fill=TINTA)
        y += 54

    d.line((MARGEM, rodape_y, LARGURA - MARGEM, rodape_y), fill=(220, 220, 215), width=2)
    f_rodape = _fonte(30)
    d.text(
        (MARGEM, rodape_y + 24),
        f"{ROTULO_DATA[gasto.fase]} {data_curta(gasto.data)}",
        font=f_rodape,
        fill=TINTA,
    )
    d.text((MARGEM, rodape_y + 66), f"Fonte: {gasto.fonte_nome}", font=f_rodape, fill=SUAVE)
    d.text((MARGEM, rodape_y + 104), f"{MUNICIPIO} (BA)", font=f_rodape, fill=SUAVE)

    destino.parent.mkdir(parents=True, exist_ok=True)
    img.save(destino, "PNG", optimize=True)
    return destino
