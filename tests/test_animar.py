import numpy as np
from PIL import Image

from pauta.animar import camadas_aquarela, revelar_pinceladas, revelar_traco, tempos


def test_traco_revela_ao_longo_da_linha():
    a = np.zeros((40, 200), np.float32)
    a[20, 10:190] = 1  # uma linha horizontal: começa na ponta esquerda e anda para a direita
    rev, caminho = revelar_traco(a)
    assert rev[20, 12] < rev[20, 100] < rev[20, 186] <= 1.0
    assert rev[0, 0] > 1.5 and caminho  # fora da linha nunca pinta; a ferramenta tem caminho


def test_pinceladas_cobrem_a_area_em_ordem():
    a = np.zeros((300, 300), np.float32)
    a[50:250, 50:250] = 1
    rev, caminho = revelar_pinceladas(a, seed=1)
    assert (rev[50:250, 50:250] <= 1.0).all()  # sem buraco dentro da mancha
    assert rev[60, 150] < rev[240, 150]  # fileiras de cima antes das de baixo
    assert [t for t, _, _ in caminho] == sorted(t for t, _, _ in caminho)


def test_camadas_e_roteiro_em_sequencia():
    etapas = [Image.new("RGB", (120, 200), (250, 246, 238))]
    for i, cor in enumerate([(230, 220, 200), (200, 150, 90), (180, 120, 70), (60, 40, 30), (150, 60, 40)]):
        im = etapas[-1].copy()
        im.paste(cor, (20 + 5 * i, 40 + 10 * i, 100, 160))
        etapas.append(im)
    _, camadas = camadas_aquarela(etapas, seed=3)
    assert [c.nome for c in camadas][0] == "traco" and camadas[-1].nome == "respingos"
    janelas = tempos(camadas)
    assert all(b[0] >= a[0] + a[1] for a, b in zip(janelas, janelas[1:]))  # uma ferramenta por vez


def test_portao_reprova_video_parado_e_aprova_pintura():
    from pauta.conferir import avaliar
    pintando = np.full(150, 0.02)            # 15 s mexendo
    assert avaliar(pintando)["ok"]
    slide = np.r_[np.full(10, 0.3), np.zeros(30), np.full(10, 0.3), np.zeros(30), np.zeros(30)]  # fusão, 3 s parado, fusão...
    r = avaliar(slide)
    assert not r["ok"] and r["parado_max_s"] >= 3.0
