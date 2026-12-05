"""Pen & wash: traço de caneta firme e aguadas soltas, levemente fora do traço, sobre papel branco."""
import numpy as np

from pauta.estilos import Watercolor, cor_aguada, tracos


def pintar(col, seed, cenario):
    p = Watercolor(col.W, col.H, seed=seed, paper_tone="#fdfcf8")
    p.paper()
    p.stage("papel")
    tracos(p, col, forca=1.0, cor="#1b1b1f", ganho=1.8)
    p.stage("traço")
    for nome, m in col.materiais.items():  # aguada deslocada 4 px: o "erro" de registro típico do estilo
        p.glaze(p.soften(np.roll(np.roll(m, 4, 0), -3, 1), 4, 0.35), cor_aguada(col.cores[nome], claro=0.45), 0.5,
                edge=0.45, gran=0.4, variation=0.25)
    p.stage("aguadas")
    if cenario:
        x0, y0, x1, y1 = col.caixa
        sh = p.blobs([((x0 + x1) / 2, y1 - 6, 0.42 * (x1 - x0), 16)], rough=0.2, soft=8, ragged=0.35)
        p.glaze(sh, np.array([0.55, 0.55, 0.6], np.float32), 0.35, edge=0.3, gran=0.4)
        p.stage("sombra")
    img = p.composite()
    return [s[1] for s in p.stages] + [img], img
