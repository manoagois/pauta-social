"""Aquarela com traço de caneta (opção B aprovada no teste da Mole, 2026-12-02)."""
import numpy as np

from pauta.estilos import Watercolor, blur, cor_aguada, escurecer, regioes, sala, tracos


def pintar(col, seed, cenario):
    p = Watercolor(col.W, col.H, seed=seed, paper_tone="#faf6ee")
    p.paper()
    p.stage("papel")
    if cenario:
        sala(p, col)
        p.stage("sala")
    soft = lambda m, s=2.5, r=0.25: p.soften(np.clip(m, 0, 1), s, r)
    ls = blur(col.lum, 5)  # mapa tonal suave: formas grandes, sem "camuflagem"
    for nome, m in col.materiais.items():
        base = cor_aguada(col.cores[nome])
        med = float(np.median(col.lum[m > 0.5])) if (m > 0.5).any() else 0.5
        p.glaze(soft(m, 2), base, 0.75, edge=0.55, gran=0.35, variation=0.12)
        for r in regioes(m, col.bordas):  # cada almofada/peça ganha uma aguada própria: a borda molhada separa as partes
            p.glaze(soft(r, 3, 0.3), base, float(p.rng.uniform(0.06, 0.14)), edge=0.6, gran=0.3, variation=0.1)
        p.stage(f"aguada {nome}")  # etapas finas: o vídeo mostra cor e sombra material por material
        p.glaze(soft(m * np.clip((med - ls) * 6, 0, 1), 6, 0.25), escurecer(base, 0.75), 0.5, edge=0.2, gran=0.4, variation=0.12)
        p.glaze(soft(m * np.clip((med - 0.12 - ls) * 8, 0, 1), 4, 0.25), escurecer(base, 0.5), 0.4, edge=0.2, gran=0.45, variation=0.1)
        p.lift(soft(m * np.clip((ls - med - 0.08) * 6, 0, 1), 5, 0.25), 0.4)
        p.stage(f"sombra {nome}")
    tracos(p, col)
    p.stage("traço")
    if cenario:
        maior = max(col.materiais, key=lambda k: col.materiais[k].sum())
        x0, y0, x1, y1 = col.caixa
        p.splatter(cor_aguada(col.cores[maior]), 14, box=(x0, y0, x1, y1), size=(1.2, 3), strength=0.4)
    img = p.composite()
    return [s[1] for s in p.stages] + [img], img
