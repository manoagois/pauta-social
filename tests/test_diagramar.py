import pytest
from PIL import Image

from pauta.diagramar import peca
from pauta.perfil import carregar_perfil

PERFIL = carregar_perfil("exemplo")
STORY = Image.new("RGB", (1080, 1920), "#f4f1ea")
FEED = Image.new("RGB", (1080, 1350), "#f4f1ea")


@pytest.mark.parametrize("titulo", ["Mole", "Poltrona Mole com Banqueta Edição Especial 2026"])
def test_story_area_segura(titulo):
    im = peca("story", STORY, titulo, "Sergio Rodrigues, 1957", PERFIL)
    assert im.size == (1080, 1920)
    assert all(250 <= y0 and y1 <= 1580 and 0 <= x0 and x1 <= 1080 for x0, y0, x1, y1 in im.info["caixas"])


def test_feed_tamanho():
    im = peca("feed", FEED, "Mole", "Sergio Rodrigues, 1957", PERFIL)
    assert im.size == (1080, 1350) and all(x1 <= 1080 and y1 <= 1350 for _, _, x1, y1 in im.info["caixas"])


def test_arte_de_tamanho_errado():
    with pytest.raises(ValueError):
        peca("story", FEED, "Mole", "x", PERFIL)


def test_texto_claro_em_fundo_escuro():
    im = peca("feed", Image.new("RGB", (1080, 1350), "#1d3f6e"), "Mole", "Sergio Rodrigues, 1957", PERFIL)
    x0, y0, x1, y1 = im.info["caixas"][-2]  # título
    assert max(im.crop((x0, y0, x1, y1)).convert("L").get_flattened_data()) > 200


LONGO = "Sergio Rodrigues e Jader Almeida em colaboração especial com o estúdio parceiro, 1957 a 2026"


@pytest.mark.parametrize("formato,arte,limite", [("story", STORY, 1580), ("feed", FEED, 1300)])
def test_credito_longo_dentro_da_area(formato, arte, limite):  # revisão I5
    im = peca(formato, arte, "Poltrona Mole com Banqueta Edição Especial", LONGO, PERFIL)
    assert all(0 <= x0 and x1 <= 1080 and y1 <= limite for x0, _, x1, y1 in im.info["caixas"])


def test_titulo_impossivel_pede_para_encurtar():  # revisão I4
    with pytest.raises(ValueError):
        peca("story", STORY, "Poltronaextremamentecompridaquenaocabeemlugarnenhum" * 2, "x", PERFIL)
    with pytest.raises(ValueError):
        peca("feed", FEED, " ".join(["palavra"] * 40), "x", PERFIL)
