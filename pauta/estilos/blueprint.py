"""Blueprint: linhas claras sobre azul-da-prússia com grade, sem cotas (croquis não levam setas de medida)."""
import numpy as np
from PIL import Image

from pauta.estilos import blur, contorno

AZUL = np.array([0x1d, 0x3f, 0x6e], np.float32) / 255
TINTA = np.array([0.92, 0.95, 0.98], np.float32)


def pintar(col, seed, cenario):
    rng = np.random.default_rng(seed)
    H, W = col.H, col.W
    grao = blur(rng.random((H, W), np.float32), 1.2) - 0.5
    img = np.ones((H, W, 3), np.float32) * AZUL * (1 + 0.06 * grao[..., None])
    etapas = []
    snap = lambda: etapas.append(Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8)))
    snap()
    if cenario:
        grade = np.zeros((H, W), np.float32)
        grade[::40, :] = 1
        grade[:, ::40] = 1
        img[:] = img + (TINTA - img) * (0.10 * grade)[..., None]
        snap()

    def tinta(mask, a):
        img[:] = img + (TINTA - img) * np.clip(mask * a, 0, 1)[..., None]

    tinta(col.sil, 0.12)  # preenchimento leve: o produto se destaca da grade
    snap()
    tinta(contorno(col.sil, 5), 0.95)
    snap()
    tinta(np.clip(col.bordas * 1.4, 0, 1) * blur(col.sil, 1) * (0.7 + 0.3 * rng.random((H, W))), 0.85)
    snap()
    final = Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8))
    return etapas + [final], final
