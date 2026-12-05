"""Linha contínua: croqui em tinta preta sobre branco, com uma única cor de destaque bem leve."""
import numpy as np

from pauta.estilos import Watercolor, cor_aguada, tracos


def pintar(col, seed, cenario):
    p = Watercolor(col.W, col.H, seed=seed, paper_tone="#ffffff")
    p.stage("papel")
    tracos(p, col, forca=0.75, cor="#141414", ganho=0.8)
    p.stage("contorno")
    maior = max(col.materiais, key=lambda k: col.materiais[k].sum())
    p.glaze(p.soften(col.materiais[maior], 5, 0.4), cor_aguada(col.cores[maior], claro=0.55), 0.14, edge=0.15, gran=0.2, variation=0.05)
    p.stage("destaque")
    if cenario:
        x0, _, x1, y1 = col.caixa
        p.line([(x0 - 0.1 * (x1 - x0), y1), (x1 + 0.1 * (x1 - x0), y1 + 2)], width=1.6, colour=np.array([0.1, 0.1, 0.1], np.float32), strength=0.6)
        p.stage("chão")
    img = p.composite()
    return [s[1] for s in p.stages] + [img], img
