from pauta.entrega import organizar_entrega

LEG = """# Legendas

## 2026-12-02
Mole, Sergio Rodrigues, 1957.
Design transforma.

## 2026-12-04
Projeto X. Arquitetura: Fulana.
"""


def test_organiza_por_data(tmp_path):
    for n in ("2026-12-02_feed-01.png", "2026-12-02_story-01.png", "2026-12-04_carrossel-01_01.jpg", "calendario.md"):
        (tmp_path / n).write_bytes(b"x")
    (tmp_path / "legendas.md").write_text(LEG, encoding="utf-8")
    dias = organizar_entrega(tmp_path)
    assert sorted(p.name for p in dias) == ["2026-12-02", "2026-12-04"]
    assert sorted(p.name for p in (tmp_path / "2026-12-02").iterdir()) == ["feed-01.png", "legenda.txt", "story-01.png"]
    assert (tmp_path / "2026-12-02" / "legenda.txt").read_text(encoding="utf-8") == "Mole, Sergio Rodrigues, 1957.\nDesign transforma.\n"
    assert (tmp_path / "2026-12-04" / "carrossel-01_01.jpg").exists() and (tmp_path / "calendario.md").exists()


def test_idempotente_e_sem_legenda(tmp_path):
    (tmp_path / "2026-12-06_story-01.png").write_bytes(b"x")
    organizar_entrega(tmp_path); organizar_entrega(tmp_path)
    assert [p.name for p in (tmp_path / "2026-12-06").iterdir()] == ["story-01.png"]
