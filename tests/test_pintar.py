from pathlib import Path

import numpy as np
import pytest
from PIL import Image

from pauta.pintar import ESTILOS, PinturaInfiel, iou, pintar
from pauta.segmentar import segmentar

FIX = Path(__file__).parent / "fixtures"
CAIXA = (100, 620, 980, 1270)


@pytest.fixture(scope="module")
def mole():  # poltrona sintética (tests/fixtures/poltrona.jpg)
    return segmentar(FIX / "poltrona.jpg")


@pytest.mark.parametrize("estilo", ["aquarela", "pen_wash", "linha_continua", "blueprint"])
def test_estilo_renderiza_e_e_fiel(estilo, mole):
    p = pintar(mole, estilo, (1080, 1920), CAIXA, seed=57)
    assert p.imagem.size == (1080, 1920) and len(p.etapas) >= 4
    assert p.iou >= 0.90


def test_feed_4x5(mole):
    assert pintar(mole, "aquarela", (1080, 1350), (120, 300, 960, 1000), seed=3).imagem.size == (1080, 1350)


def test_determinismo(mole):
    a = pintar(mole, "pen_wash", (1080, 1920), CAIXA, seed=1)
    b = pintar(mole, "pen_wash", (1080, 1920), CAIXA, seed=1)
    assert np.array_equal(np.asarray(a.imagem), np.asarray(b.imagem))


def test_estilo_desconhecido(mole):
    with pytest.raises(KeyError):
        pintar(mole, "pixel", (1080, 1920), CAIXA, seed=1)


def test_trava_de_fidelidade(mole, monkeypatch):
    import pauta.pintar as mod
    monkeypatch.setitem(mod.ESTILOS, "vazio", lambda col, seed, cenario: ([], Image.new("RGB", (col.W, col.H), "white")))
    with pytest.raises(PinturaInfiel):
        pintar(mole, "vazio", (1080, 1920), CAIXA, seed=1)


def test_iou():
    a = np.zeros((4, 4), bool); a[:2] = True
    assert iou(a, a) == 1.0 and iou(a, ~a) == 0.0
    assert set(ESTILOS) >= {"aquarela", "pen_wash", "linha_continua", "blueprint"}
