"""Pinta o produto segmentado num estilo, com trava de fidelidade da silhueta."""
from dataclasses import dataclass

import numpy as np
from PIL import Image, ImageFilter

from pauta.segmentar import Segmento, _preencher_buracos


class PinturaInfiel(Exception):
    """A silhueta pintada se afastou demais da foto (IoU abaixo do mínimo)."""


IOU_MINIMO = 0.90


@dataclass
class Colocado:
    """Segmento redimensionado e posicionado na tela final."""
    W: int
    H: int
    sil: np.ndarray                    # float32 0..1
    materiais: dict[str, np.ndarray]   # float32 0..1
    cores: dict[str, tuple[int, int, int]]
    lum: np.ndarray
    bordas: np.ndarray
    caixa: tuple[int, int, int, int]   # bbox real do produto na tela (x0, y0, x1, y1)


@dataclass
class Pintura:
    imagem: Image.Image
    etapas: list[Image.Image]
    sil_pintada: np.ndarray
    iou: float


def iou(a: np.ndarray, b: np.ndarray) -> float:
    u = np.logical_or(a, b).sum()
    return float(np.logical_and(a, b).sum() / u) if u else 1.0


def colocar(seg: Segmento, tamanho: tuple[int, int], caixa: tuple[int, int, int, int]) -> Colocado:
    """Encaixa o produto na caixa mantendo a proporção: centrado na horizontal, apoiado na base."""
    W, H = tamanho
    ys, xs = np.nonzero(seg.sil)
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    bw, bh = caixa[2] - caixa[0], caixa[3] - caixa[1]
    sc = min(bw / (x1 - x0), bh / (y1 - y0))
    tw, th = max(1, round((x1 - x0) * sc)), max(1, round((y1 - y0) * sc))
    px, py = caixa[0] + (bw - tw) // 2, caixa[3] - th

    def p(arr):
        r = np.asarray(Image.fromarray(arr[y0:y1, x0:x1].astype(np.float32)).resize((tw, th), Image.BILINEAR), np.float32)
        out = np.zeros((H, W), np.float32)
        out[py:py + th, px:px + tw] = r
        return out

    return Colocado(W, H, p(seg.sil), {k: p(m) for k, m in seg.materiais.items()}, dict(seg.cores),
                    p(seg.lum), p(seg.bordas), (px, py, px + tw, py + th))


def _silhueta_pintada(img: Image.Image) -> np.ndarray:
    a = np.asarray(img.convert("RGB"), np.float32) / 255
    fundo = np.median(np.concatenate([a[0], a[-1], a[:, 0], a[:, -1]]), 0)
    m = np.abs(a - fundo).max(2) > 0.08
    m = np.asarray(Image.fromarray(m.astype(np.uint8) * 255).filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.MinFilter(5))) > 127
    return _preencher_buracos(m)


def _estilos():
    from pauta.estilos import aquarela, blueprint, linha_continua, pen_wash
    return {"aquarela": aquarela.pintar, "pen_wash": pen_wash.pintar,
            "linha_continua": linha_continua.pintar, "blueprint": blueprint.pintar}


# estilo(col: Colocado, seed: int, cenario: bool) -> (etapas: list[Image], final: Image)
ESTILOS = _estilos()


def pintar(seg: Segmento, estilo: str, tamanho: tuple[int, int], caixa: tuple[int, int, int, int],
           seed: int, cenario: bool = True) -> Pintura:
    fn = ESTILOS[estilo]  # KeyError para estilo inexistente
    col = colocar(seg, tamanho, caixa)
    _, so_produto = fn(col, seed, False)  # sem cenário, para medir a silhueta pintada
    sil_p = _silhueta_pintada(so_produto)
    nota = iou(sil_p, col.sil > 0.5)
    if nota < IOU_MINIMO:
        raise PinturaInfiel(f"{estilo}: IoU {nota:.3f} < {IOU_MINIMO}")
    etapas, final = (fn(col, seed, True) if cenario else ([], so_produto))
    return Pintura(final, etapas, sil_p, nota)
