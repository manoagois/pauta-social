import pytest
from PIL import Image, ImageCms

from pauta.carrossel import conferir_grupos, dividir, exportar_carrossel, listar_fotos


def _foto(p, tam=(3000, 2000), cor="gray"):
    Image.new("RGB", tam, cor).save(p, quality=90)
    return p


def test_dividir_equilibrado():
    grupos = dividir([f"f{i}" for i in range(25)], 3)
    assert [len(g) for g in grupos] == [9, 8, 8] and sum(grupos, []) == [f"f{i}" for i in range(25)]


def test_dividir_limites():
    with pytest.raises(ValueError):
        dividir(list(range(31)), 3)   # mais de 10 por carrossel: escolher antes
    with pytest.raises(ValueError):
        dividir(list(range(8)), 3)    # menos de 3 por carrossel
    conferir_grupos([[1, 2, 3], list(range(10))])
    with pytest.raises(ValueError):
        conferir_grupos([[1, 2, 3], [1, 2]])  # mínimo de 3 cards, também com --ordem


def test_listar_ignora_nao_fotos(tmp_path):
    _foto(tmp_path / "b.jpg"); _foto(tmp_path / "a.JPG"); (tmp_path / "x.txt").write_text("x")
    assert [p.name for p in listar_fotos(tmp_path)] == ["a.JPG", "b.jpg"]


def test_exportar_4x5_sem_intervencao(tmp_path):
    srgb = ImageCms.ImageCmsProfile(ImageCms.createProfile("sRGB")).tobytes()
    h = tmp_path / "h.jpg"; Image.new("RGB", (3000, 2000), (200, 10, 10)).save(h, icc_profile=srgb)
    v = _foto(tmp_path / "v.jpg", (2000, 3000), (10, 10, 200))
    out = exportar_carrossel([h, v], tmp_path / "saida", "2026-12-04_carrossel-01")
    assert [p.name for p in out] == ["2026-12-04_carrossel-01_01.jpg", "2026-12-04_carrossel-01_02.jpg"]
    a = Image.open(out[0])
    assert a.size == (1080, 1350) and a.info.get("icc_profile") == srgb
    assert a.getpixel((540, 675)) == pytest.approx((200, 10, 10), abs=6)  # foto pura: sem texto nem arte
