"""Estilos de pintura. Cada módulo expõe pintar(col: Colocado, seed: int, cenario: bool) -> (etapas, imagem)."""
import colorsys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import pauta  # noqa: F401  (põe vendor/claude-drawing/lib no sys.path)
from watercolor import Watercolor, blur  # noqa: E402


def cor_aguada(rgb, claro=0.35, sat=1.1):
    """Cor de aguada a partir da cor média do material: mesmo matiz, mais clara (a aguada escurece ao sobrepor)."""
    h, s, v = colorsys.rgb_to_hsv(*(c / 255 for c in rgb))
    return np.array(colorsys.hsv_to_rgb(h, min(1.0, s * sat), claro + (1 - claro) * v), np.float32)


def escurecer(c, f):
    return np.clip(c * f, 0, 1).astype(np.float32)


def contorno(sil, largura=3):
    m = Image.fromarray((np.clip(sil, 0, 1) * 255).astype(np.uint8))
    return np.clip(sil - np.asarray(m.filter(ImageFilter.MinFilter(largura)), np.float32) / 255, 0, 1)


def regioes(mask, bordas, min_frac=0.005, maximo=30):
    """Divide um material em regiões separadas pelas bordas internas (almofadas, peças de madeira)."""
    livre = ((mask > 0.5) & (blur(bordas, 1.5) < 0.25)).astype(np.uint8) * 255
    im = Image.fromarray(livre).copy()
    area_min = max(1, int(min_frac * (mask > 0.5).sum()))
    out = []
    for k in range(maximo):
        a = np.asarray(im)
        ys, xs = np.nonzero(a == 255)
        if len(xs) == 0:
            break
        ImageDraw.floodfill(im, (int(xs[0]), int(ys[0])), 100)
        comp = np.asarray(im) == 100
        if comp.sum() >= area_min:
            out.append(comp.astype(np.float32))
        im = Image.fromarray(np.where(comp, 0, np.asarray(im)).astype(np.uint8)).copy()
    return out


def sala(p: Watercolor, col, tons=("#d9cbb6", "#efe4d2", "#c9b08e", "#8c7560", "#a88c6a")):
    """Cenário em aquarela: parede, chão, luz de janela, sombra projetada (posições relativas ao produto)."""
    x0, y0, x1, y1 = col.caixa
    W, H = p.W, p.H
    piso = int(y1 - 0.18 * (y1 - y0))
    hx = lambda h: np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], np.float32) / 255
    p.gradient_wash(0, piso, top=hx(tons[0]), bottom=hx(tons[1]), strength=0.55, soft_bottom=18)
    chao = np.clip((p.YY - piso) / 4, 0, 1) * np.clip(1 - (p.YY - piso) / (H - piso + 1) * 0.65, 0.35, 1)
    p.glaze(chao, hx(tons[2]), 0.45, edge=0.1, gran=0.5)
    jx = 0.11 * W
    p.lift(p.shape([(jx, 0.09 * H), (jx + 0.32 * W, 0.07 * H), (jx + 0.32 * W, 0.4 * H), (jx, 0.43 * H)], soft=30, ragged=0.3), 0.35)
    cx, w = (x0 + x1) / 2, (x1 - x0)
    sh = p.blobs([(cx + 0.02 * w, y1 - 8, 0.41 * w, 22), (x0 + 0.37 * w, y1 - 2, 0.08 * w, 14), (x0 + 0.87 * w, y1 - 18, 0.07 * w, 12)], rough=0.15, soft=10, ragged=0.3)
    p.glaze(sh, hx(tons[3]), 0.5, edge=0.15, gran=0.4)
    for k in range(5):
        yk = piso + 90 + k * 120
        if yk < H:
            p.stroke([(0, yk), (W, yk + 8)], 2.0, hx(tons[4]), 0.25, dry=0.6, taper=(0.05, 0.1))


def tracos(p: Watercolor, col, forca=1.0, cor="#1e1410", ganho=1.6):
    """Traço de caneta: contorno + bordas internas tiradas da foto."""
    hx = np.array([int(cor[i:i + 2], 16) for i in (1, 3, 5)], np.float32) / 255
    linhas = np.maximum(np.clip(col.bordas * ganho, 0, 1) * blur(col.sil, 1), contorno(col.sil, 5))
    p.glaze(linhas * (0.65 + 0.35 * p.noise(30, 2)), hx, forca, edge=0, gran=0.3, variation=0.1)
