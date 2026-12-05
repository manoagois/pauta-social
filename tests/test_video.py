import json
import subprocess

from PIL import Image

from pauta.perfil import carregar_perfil
from pauta.video import cartela, video_pintando


def _ffprobe(p):
    s = json.loads(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                                   "stream=width,height,r_frame_rate:format=duration", "-of", "json", str(p)],
                                  capture_output=True, text=True, check=True).stdout)
    st = s["streams"][0]
    n, d = map(int, st["r_frame_rate"].split("/"))
    return st["width"], st["height"], n / d, float(s["format"]["duration"])


def test_video_reels(tmp_path):
    etapas = [Image.new("RGB", (1080, 1920), (255 - 40 * i, 240, 230)) for i in range(5)]
    final = Image.new("RGB", (1080, 1920), "white")
    c = cartela(carregar_perfil("exemplo"), ["Mole", "Sergio Rodrigues, 1957"])
    w, h, fps, dur = _ffprobe(video_pintando(etapas, final, c, tmp_path / "v.mp4"))
    assert (w, h, fps) == (1080, 1920, 30) and 12 <= dur <= 15


def test_cartela_tamanho():
    assert cartela(carregar_perfil("exemplo"), ["x"]).size == (1080, 1920)


def test_cartela_quebra_linha_longa():  # revisão I5
    from pauta.diagramar import _quebrar  # noqa: F401  (mesma rotina)
    c = cartela(carregar_perfil("exemplo"), ["Poltrona Mole com Banqueta Edição Especial Comemorativa", "Sergio Rodrigues e Jader Almeida em colaboração especial, 1957 a 2026"])
    assert c.info["caixas"] and all(0 <= x0 and x1 <= 1080 for x0, _, x1, _ in c.info["caixas"])


def test_video_sequencia_varias_pecas(tmp_path):
    from pauta.video import video_sequencia
    peca = lambda c: ([Image.new("RGB", (1080, 1920), (c, 240 - 30 * i, 230)) for i in range(4)], Image.new("RGB", (1080, 1920), "white"))
    c = cartela(carregar_perfil("exemplo"), ["Dia do Arquiteto"])
    w, h, fps, dur = _ffprobe(video_sequencia([peca(200), peca(120), peca(60)], c, tmp_path / "s.mp4", pintura=4.0, parado=1.5))
    assert (w, h, fps) == (1080, 1920, 30) and 3 * 5.5 + 2 - 0.5 <= dur <= 3 * 5.5 + 2 + 0.5


def test_pincelada_revela_por_regiao_nao_por_fusao():
    import numpy as np
    from pauta.video import campo_pincel, revelar
    a = np.zeros((400, 300, 3), np.float32); b = np.full_like(a, 255)
    meio = revelar(a, b, 0.5, campo_pincel(300, 400, seed=1))
    assert (meio < 10).mean() > 0.2 and (meio > 245).mean() > 0.2  # parte pintada, parte ainda não
    assert revelar(a, b, 0.0, campo_pincel(300, 400, seed=1)).max() < 1
    assert revelar(a, b, 1.0, campo_pincel(300, 400, seed=1)).min() > 254
