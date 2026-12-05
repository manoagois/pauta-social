"""Foto de produto em fundo claro → silhueta, máscaras de material, luminância e bordas."""
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter


class FundoInvalido(Exception):
    """A foto não tem fundo claro e uniforme (v1 só aceita produto em fundo claro)."""


@dataclass
class Segmento:
    sil: np.ndarray                      # bool HxW
    materiais: dict[str, np.ndarray]     # nome -> bool HxW, ordenados por área (m0 = maior)
    cores: dict[str, tuple[int, int, int]]
    lum: np.ndarray                      # float32 0..1
    bordas: np.ndarray                   # float32 0..1 (traço de caneta)


def _filtro(mask: np.ndarray, *filtros) -> np.ndarray:
    im = Image.fromarray(mask.astype(np.uint8) * 255)
    for f in filtros:
        im = im.filter(f)
    return np.asarray(im) > 127


def _preencher_buracos(mask: np.ndarray) -> np.ndarray:
    pad = np.pad(mask, 1).astype(np.uint8) * 255   # borda vazia garante que o flood comece no fundo
    im = Image.fromarray(pad).copy()  # fromarray compartilha o buffer só-leitura: floodfill não escreveria
    ImageDraw.floodfill(im, (0, 0), 128)
    return (np.asarray(im) != 128)[1:-1, 1:-1]


def _kmeans(x: np.ndarray, k: int, iters: int = 25) -> np.ndarray:
    rng = np.random.default_rng(0)
    c = [x[rng.integers(len(x))]]
    for _ in range(1, k):  # k-means++ determinístico
        d = np.min([((x - ci) ** 2).sum(1) for ci in c], axis=0)
        c.append(x[rng.choice(len(x), p=d / d.sum())] if d.sum() > 0 else x[0])  # produto de cor única
    c = np.array(c)
    for _ in range(iters):
        lab = np.argmin(((x[:, None, :] - c[None]) ** 2).sum(2), 1)
        c = np.array([x[lab == j].mean(0) if (lab == j).any() else c[j] for j in range(k)])
    return lab


def segmentar(foto: Path, n_materiais: int = 2) -> Segmento:
    im = Image.open(foto).convert("RGB")
    a = np.asarray(im, np.float32) / 255
    hsv = np.asarray(im.convert("HSV"), np.float32) / 255
    H, S, V = hsv[..., 0], hsv[..., 1], hsv[..., 2]

    borda = np.concatenate([a[0], a[-1], a[:, 0], a[:, -1]])
    fundo = np.median(borda, 0)
    if fundo.mean() < 0.85 or np.abs(borda - fundo).max(1).mean() > 0.08:
        raise FundoInvalido(f"fundo médio {fundo.round(2).tolist()} não é claro e uniforme")

    dist = np.abs(a - fundo).max(2)
    obj = dist > 0.12
    linhas = np.nonzero(obj.any(1))[0]
    if len(linhas) == 0 or obj.mean() < 0.005:
        raise FundoInvalido("nenhum produto encontrado na foto")
    Hh = obj.shape[0]
    # faixa de legenda do fabricante: só some se estiver separada do produto por linhas vazias
    vazias = [r for r in range(int(0.75 * Hh), Hh) if not obj[r].any() and obj[r:].any() and obj[:r].any()]
    if vazias and obj[int(0.9 * Hh):].any():
        obj[max(vazias):] = False
    # sombra cinza clara no chão: só perto da base e com pouco contraste (produto cinza-claro continua)
    ys = np.nonzero(obj.any(1))[0]
    base = ys.max() - 0.25 * (ys.max() - ys.min())
    obj &= ~((S < 0.10) & (V > 0.70) & (dist < 0.25) & (np.arange(Hh)[:, None] > base))
    obj = _filtro(obj, ImageFilter.MaxFilter(5), ImageFilter.MinFilter(5), ImageFilter.MedianFilter(9))
    sil = _preencher_buracos(obj)
    if sil.mean() < 0.005:
        raise FundoInvalido("nenhum produto encontrado na foto")

    ys, xs = np.nonzero(sil)
    # matiz domina: luz e sombra no mesmo material (couro claro x escuro) não podem virar materiais diferentes
    feat = np.stack([np.cos(2 * np.pi * H), np.sin(2 * np.pi * H), 0.05 * S], -1)[ys, xs]
    lab = _kmeans(feat, n_materiais)
    lab_img = np.zeros(sil.shape, np.uint8)
    lab_img[ys, xs] = lab + 1
    lab_img = np.array(Image.fromarray(lab_img).filter(ImageFilter.ModeFilter(9)))
    lab_img[~sil] = 0
    lab_img[sil & (lab_img == 0)] = 1 + lab[0]  # buracos do filtro de moda

    ordem = sorted(range(1, n_materiais + 1), key=lambda j: -(lab_img == j).sum())
    materiais, cores = {}, {}
    for i, j in enumerate(ordem):
        m = lab_img == j
        if m.sum() == 0:
            continue
        materiais[f"m{i}"] = m
        cores[f"m{i}"] = tuple(int(v) for v in np.median(a[m], 0) * 255)

    lum = a.mean(2)
    lb = np.asarray(Image.fromarray((lum * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(2)), np.float32)
    gy, gx = np.gradient(lb)
    bordas = np.clip((np.hypot(gx, gy) - 4) / 6, 0, 1).astype(np.float32)  # limiar do teste aprovado
    return Segmento(sil, materiais, cores, lum.astype(np.float32), bordas)
