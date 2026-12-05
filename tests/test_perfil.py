from pauta import REPO
from pauta.perfil import FALLBACK_FONTE, carregar_perfil, pasta_do_mes

FM = """---
nome: X
fontes:
  titulo: /nao/existe/Fonte.otf
  apoio: /nao/existe/Apoio.otf
logo:
cores: {fundo: "#ffffff", texto: "#111111"}
estilos_permitidos: [aquarela]
saida: /Volumes/NAO_EXISTE/X/Social {AAAA-MM}
---
# X
tom aqui
"""


def _perfil_fake(tmp_path):
    (tmp_path / "x").mkdir()
    (tmp_path / "x" / "perfil.md").write_text(FM)
    return carregar_perfil("x", raiz=tmp_path)


def test_todos_os_clientes_carregam():
    for c in sorted(d.name for d in (REPO / "clientes").iterdir() if d.is_dir() and not d.name.startswith("_")):
        p = carregar_perfil(c)
        assert p.estilos_permitidos and p.texto.strip() and all(f.exists() for f in p.fontes.values())


def test_exemplo_usa_fontes_do_repositorio():
    p = carregar_perfil("exemplo")
    assert "aquarela" in p.estilos_permitidos and p.fontes["titulo"].name == "CormorantGaramond-Italic.ttf"


def test_saida_fallback(tmp_path):
    p = _perfil_fake(tmp_path)
    assert pasta_do_mes(p, 2026, 12) == REPO / "saida" / "x" / "2026-12"


def test_fonte_ausente_usa_cormorant(tmp_path):
    assert _perfil_fake(tmp_path).fontes["titulo"] == FALLBACK_FONTE
