"""Diagrama story (1080x1920) e feed (1080x1350): logo, título e crédito com a tipografia do cliente."""
from typing import Literal

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from pauta.perfil import Perfil

FORMATOS = {"story": (1080, 1920), "feed": (1080, 1350)}
# zonas de texto: (logo_y, logo_larg_max, titulo_y, limite_inferior)
ZONAS = {"story": (260, 260, 1300, 1580), "feed": (60, 200, 1090, 1300)}
MARGEM = 80


def _hex(h, padrao=(40, 32, 28)):
    try:
        h = h.lstrip("#")
        return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
    except (AttributeError, ValueError):
        return padrao


def _quebrar(d, texto, fonte, largura):
    linhas, atual = [], ""
    for palavra in texto.split():
        teste = f"{atual} {palavra}".strip()
        if d.textlength(teste, font=fonte) <= largura or not atual:
            atual = teste
        else:
            linhas.append(atual)
            atual = palavra
    return linhas + [atual] if atual else linhas


def _encaixar(d, texto, fonte, tamanhos, largura, max_linhas, cabe=lambda alt: True):
    """Maior tamanho em que o texto cabe na largura em até max_linhas (e na altura, via `cabe`); None se não couber."""
    for tam in tamanhos:
        ft = ImageFont.truetype(str(fonte), tam)
        linhas = _quebrar(d, texto, ft, largura)
        if len(linhas) <= max_linhas and all(d.textlength(ln, font=ft) <= largura for ln in linhas) \
                and cabe(len(linhas) * int(tam * 1.1)):
            return ft, linhas, tam
    return None


def _escrever(d, linhas, ft, tam, y, largura_tela, cor, caixas):
    for ln in linhas:
        x = (largura_tela - d.textlength(ln, font=ft)) / 2
        caixas.append(tuple(int(v) for v in d.textbbox((x, y), ln, font=ft)))
        d.text((x, y), ln, font=ft, fill=cor)
        y += int(tam * 1.1)
    return y


def _logo(img, perfil, y, larg_max, caixas):
    if not perfil.logo:
        return
    lg = Image.open(perfil.logo).convert("RGBA")
    lg.thumbnail((larg_max, 90), Image.LANCZOS)
    x = (img.width - lg.width) // 2
    fundo = np.asarray(img.crop((x, y, x + lg.width, y + lg.height)).convert("L"), np.float32).mean() / 255
    marca = np.asarray(lg.convert("L"), np.float32)[np.asarray(lg)[..., 3] > 128]
    if marca.size and fundo < 0.45 and marca.mean() < 128:  # logo escuro em fundo escuro: vira branco
        branco = Image.new("L", lg.size, 255)  # inverter deixaria logo colorido na cor complementar
        lg = Image.merge("RGBA", (branco, branco, branco, lg.split()[3]))
    img.paste(lg, (x, y), lg)
    caixas.append((x, y, x + lg.width, y + lg.height))


def peca(formato: Literal["story", "feed"], arte: Image.Image, titulo: str, credito: str, perfil: Perfil) -> Image.Image:
    if arte.size != FORMATOS[formato]:
        raise ValueError(f"arte {arte.size} não é {formato} {FORMATOS[formato]}")
    img = arte.convert("RGB").copy()
    d = ImageDraw.Draw(img)
    logo_y, logo_larg, y, limite = ZONAS[formato]
    zona = np.asarray(img.crop((0, y, img.width, limite)).convert("L"), np.float32).mean() / 255
    cor = _hex(perfil.cores.get("texto")) if zona >= 0.45 else (244, 241, 234)  # fundo escuro: texto claro
    caixas: list[tuple[int, int, int, int]] = []
    _logo(img, perfil, logo_y, logo_larg, caixas)

    largura = img.width - 2 * MARGEM
    cred = None
    if credito:  # crédito: 28 px, encolhe até 20 e quebra em até 2 linhas
        cred = _encaixar(d, credito, perfil.fontes.get("apoio", perfil.fontes["titulo"]), range(28, 19, -2), largura, 2)
        if cred is None:
            raise ValueError(f"crédito longo demais para o {formato}: encurte '{credito}'")
    alt_cred = (30 + len(cred[1]) * int(cred[2] * 1.1)) if cred else 0
    tit = _encaixar(d, titulo, perfil.fontes["titulo"], range(150 if formato == "story" else 110, 47, -6), largura, 2,
                    cabe=lambda alt: y + alt + alt_cred <= limite)
    if tit is None:
        raise ValueError(f"título longo demais para o {formato}: encurte '{titulo}'")
    y = _escrever(d, tit[1], tit[0], tit[2], y, img.width, cor, caixas)
    if cred:
        _escrever(d, cred[1], cred[0], cred[2], y + 30, img.width, cor, caixas)
    img.info["caixas"] = caixas
    return img
