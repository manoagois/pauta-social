from pathlib import Path

import numpy as np
import pytest
from PIL import Image, ImageDraw

from pauta.segmentar import FundoInvalido, segmentar

FIX = Path(__file__).parent / "fixtures"
AREA_BLOCOS = 300 * 200 + 300 * 100  # bloco vermelho + bloco laranja


def _salvar(tmp_path, img, nome="p.png"):
    p = tmp_path / nome
    img.save(p)
    return p


def img_sintetica(tmp_path):
    im = Image.new("RGB", (600, 600), "white")
    d = ImageDraw.Draw(im)
    d.ellipse((120, 470, 480, 520), fill=(205, 205, 205))  # sombra cinza no chão
    d.rectangle((150, 150, 449, 349), fill=(140, 40, 35))   # couro
    d.rectangle((150, 350, 449, 449), fill=(210, 150, 80))  # madeira
    return _salvar(tmp_path, im)


def img_preta(tmp_path):
    im = Image.new("RGB", (600, 600), "white")
    ImageDraw.Draw(im).rectangle((200, 200, 400, 450), fill=(20, 20, 20))
    return _salvar(tmp_path, im)


def img_fundo_escuro(tmp_path):
    im = Image.new("RGB", (600, 600), (60, 70, 80))
    ImageDraw.Draw(im).rectangle((200, 200, 400, 450), fill=(200, 120, 60))
    return _salvar(tmp_path, im)


def test_sintetico_dois_materiais(tmp_path):
    s = segmentar(img_sintetica(tmp_path))
    assert s.sil.sum() == pytest.approx(AREA_BLOCOS, rel=0.03)  # sombra excluída
    assert len(s.materiais) == 2
    assert s.lum.shape == s.sil.shape and s.bordas.max() <= 1.0


def test_produto_neutro_em_branco(tmp_path):
    assert segmentar(img_preta(tmp_path)).sil.mean() > 0.05


def test_fundo_escuro_rejeitado(tmp_path):
    with pytest.raises(FundoInvalido):
        segmentar(img_fundo_escuro(tmp_path))


def test_poltrona_real():
    s = segmentar(FIX / "poltrona.jpg")
    assert 0.25 < s.sil.mean() < 0.35 and len(s.materiais) == 2
    couro = max(s.cores, key=lambda k: s.materiais[k].sum())
    r, g, b = s.cores[couro]
    assert r > g and r > b  # couro marrom-avermelhado é o material maior


def test_produto_cinza_claro_nao_some(tmp_path):  # revisão C1
    im = Image.new("RGB", (600, 600), "white")
    d = ImageDraw.Draw(im)
    d.rectangle((150, 200, 449, 399), fill=(185, 185, 185))
    d.rectangle((160, 400, 180, 460), fill=(60, 40, 30)); d.rectangle((420, 400, 440, 460), fill=(60, 40, 30))
    assert segmentar(_salvar(tmp_path, im)).sil.sum() >= 0.9 * (300 * 200)


def test_sem_produto_vira_fundo_invalido(tmp_path):  # revisão I2
    with pytest.raises(FundoInvalido):
        segmentar(_salvar(tmp_path, Image.new("RGB", (400, 400), "white")))


def test_pe_do_produto_perto_da_borda_inferior(tmp_path):  # revisão I3
    im = Image.new("RGB", (600, 800), "white")
    ImageDraw.Draw(im).rectangle((150, 300, 449, 789), fill=(140, 60, 40))
    assert segmentar(_salvar(tmp_path, im)).sil.sum() >= 0.97 * (300 * 490)


def test_legenda_do_fabricante_removida(tmp_path):
    im = Image.new("RGB", (600, 800), "white")
    d = ImageDraw.Draw(im)
    d.rectangle((150, 200, 449, 600), fill=(140, 60, 40))
    d.rectangle((100, 760, 500, 770), fill=(120, 120, 120))  # faixa de texto separada do produto
    s = segmentar(_salvar(tmp_path, im))
    assert not s.sil[740:].any()
