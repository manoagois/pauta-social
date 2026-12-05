"""Aquarela que se pinta sozinha: camadas + mapas de revelação para o HyperFrames.

Cada etapa da aquarela vira uma camada RGBA e um mapa de revelação (cinza: claro = pintado
antes). O traço de caneta revela ao longo do comprimento de cada linha (a caneta anda); as
aguadas e a sala revelam pincelada por pincelada, em fileiras de vai e volta. O HTML do
HyperFrames só move um limiar sobre cada mapa, então o vídeo é idêntico a cada render.
"""
import html as _html
import json
import shutil
from collections import deque
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

from pauta.pintar import colocar
from pauta.segmentar import Segmento

INK, LIMIAR = 1, 3  # ganho e diferença mínima (0..255) para um pixel contar como mudado


@dataclass
class Camada:
    nome: str
    rgba: Image.Image
    revela: np.ndarray            # float32 0..1 (ordem de pintura); 2 = nunca pinta
    caminho: list = field(default_factory=list)  # [(t 0..1, x, y)] da ponta (caneta ou pincel)


def _diff(antes: np.ndarray, depois: np.ndarray) -> tuple[Image.Image, np.ndarray]:
    d = np.abs(depois - antes).max(2)
    alfa = np.clip((d - LIMIAR) / 18, 0, 1)
    alfa = np.asarray(Image.fromarray((alfa * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1)), np.float32) / 255
    return Image.fromarray(np.dstack([depois.astype(np.uint8), (alfa * 255).astype(np.uint8)]), "RGBA"), alfa


def revelar_traco(alfa: np.ndarray, passo: int = 2) -> tuple[np.ndarray, list]:
    """Ordem ao longo das linhas: componente por componente (de cima para baixo), cada uma
    percorrida a partir do ponto mais alto (distância geodésica). Devolve mapa e caminho da caneta."""
    H, W = alfa.shape
    m = alfa[::passo, ::passo] > 0.25
    h, w = m.shape
    comp = -np.ones((h, w), np.int32)
    dist = np.zeros((h, w), np.float32)
    comps = []
    for y0, x0 in zip(*np.nonzero(m)):  # nonzero varre linha a linha: a 1ª célula de cada componente é a mais alta
        if comp[y0, x0] >= 0:
            continue
        k, fila, cel = len(comps), deque([(y0, x0)]), []
        comp[y0, x0] = k
        while fila:
            y, x = fila.popleft()
            cel.append((y, x))
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    yy, xx = y + dy, x + dx
                    if 0 <= yy < h and 0 <= xx < w and m[yy, xx] and comp[yy, xx] < 0:
                        comp[yy, xx] = k
                        dist[yy, xx] = dist[y, x] + 1
                        fila.append((yy, xx))
        comps.append(cel)
    total = float(sum(len(c) for c in comps)) or 1.0
    rev = np.full((h, w), 2.0, np.float32)
    caminho, ini = [], 0.0
    for cel in comps:
        ys, xs = np.array(cel).T
        d = dist[ys, xs] - dist[ys, xs].min()
        dur = len(cel) / total
        loc = d / max(d.max(), 1)
        rev[ys, xs] = ini + loc * dur
        if len(cel) > 6:
            for q in np.linspace(0, 1, max(2, int(dur * 120))):
                i = int(np.argmin(np.abs(loc - q)))
                caminho.append((float(ini + q * dur), float(xs[i] * passo), float(ys[i] * passo)))
        ini += dur
    rev = np.asarray(Image.fromarray(rev).resize((W, H), Image.NEAREST), np.float32)
    # pixel de borda antialiasada que ficou fora da máscara reduzida: herda o vizinho mais cedo
    viz = np.asarray(Image.fromarray(np.where(rev > 1.5, 255, rev * 250).astype(np.uint8)).filter(ImageFilter.MinFilter(5)), np.float32) / 250
    rev = np.where((rev > 1.5) & (alfa > 0.02) & (viz <= 1.0), viz, rev)
    return rev, caminho


def revelar_pinceladas(alfa: np.ndarray, seed: int, largura: int = 34, comprimento: int = 110,
                       espaco: int = 24, inclinacao: float = 0.18) -> tuple[np.ndarray, list]:
    """Pinceladas ovais em fileiras de vai e volta sobre a área da camada; cada uma revela do
    início para o fim do gesto. Devolve mapa e caminho do pincel (centro de cada pincelada)."""
    H, W = alfa.shape
    rng = np.random.default_rng(seed)
    ys, xs = np.nonzero(alfa > 0.05)
    if len(ys) == 0:
        return np.full((H, W), 2.0, np.float32), []
    y0, y1, x0, x1 = ys.min(), ys.max(), xs.min(), xs.max()
    marcas = []
    for i, yc in enumerate(range(y0, y1 + espaco, espaco)):
        fila = list(range(x0, x1 + 1, max(1, comprimento // 2)))
        for xc in (fila if i % 2 == 0 else fila[::-1]):
            cx, cy = xc + rng.uniform(-8, 8), yc + rng.uniform(-6, 6)
            r = int(comprimento * 0.6)
            ya, yb, xa, xb = max(0, int(cy) - r), min(H, int(cy) + r), max(0, int(cx) - r), min(W, int(cx) + r)
            if ya >= yb or xa >= xb or (alfa[ya:yb, xa:xb] > 0.05).mean() < 0.04:  # pixel solto não chama o pincel
                continue
            marcas.append((cx, cy, (1 if i % 2 == 0 else -1), rng.uniform(-inclinacao, inclinacao), (ya, yb, xa, xb)))
    rev = np.full((H, W), 2.0, np.float32)
    n = len(marcas)
    caminho = []
    for k, (cx, cy, sentido, ang, (ya, yb, xa, xb)) in enumerate(marcas):
        t0, dt = k / n, 2.5 / n  # pinceladas vizinhas se sobrepõem no tempo: o gesto é contínuo
        yy, xx = np.mgrid[ya:yb, xa:xb]
        c, s = np.cos(ang), np.sin(ang)
        u = ((xx - cx) * c + (yy - cy) * s) * sentido
        v = -(xx - cx) * s + (yy - cy) * c
        dentro = (u / (comprimento / 2)) ** 2 + (v / (largura / 2)) ** 2 <= 1
        t = t0 + dt * np.clip(u / comprimento + 0.5, 0, 1)
        bloco = rev[ya:yb, xa:xb]
        rev[ya:yb, xa:xb] = np.where(dentro, np.minimum(bloco, t), bloco)
        caminho.append((float(t0 + dt * 0.5), float(cx), float(cy)))
    # buracos entre pinceladas: herdam a pincelada vizinha mais cedo
    for _ in range(6):
        buraco = (rev > 1.5) & (alfa > 0.02)
        if not buraco.any():
            break
        viz = np.asarray(Image.fromarray(np.clip(rev * 120, 0, 255).astype(np.uint8)).filter(ImageFilter.MinFilter(9)), np.float32) / 120
        rev = np.where(buraco & (viz <= 1.0), viz, rev)
    rev = np.where((rev > 1.5) & (alfa > 0.02), 1.0, rev)
    return rev, caminho


def camadas_aquarela(etapas: list[Image.Image], seed: int) -> tuple[Image.Image, list[Camada]]:
    """etapas da aquarela com cenário: papel, sala, (aguada|sombra) por material..., traço, final."""
    q = [np.asarray(e.convert("RGB"), np.float32) for e in etapas]
    if len(q) < 5:
        raise ValueError(f"aquarela com cenário tem ao menos 5 etapas, vieram {len(q)}")
    papel = etapas[0].convert("RGB")
    out = []
    rgba, a = _diff(q[0], q[1])
    rev, cam = revelar_pinceladas(a, seed, largura=110, comprimento=320, espaco=80, inclinacao=0.08)
    sala = Camada("sala", rgba, rev, cam)
    for i in range(2, len(q) - 2):
        rgba, a = _diff(q[i - 1], q[i])
        sombra = i % 2 == 1  # aguada, sombra, aguada, sombra...
        rev, cam = revelar_pinceladas(a, seed + i, largura=26 if sombra else 34, comprimento=80 if sombra else 110,
                                      espaco=18 if sombra else 24)
        out.append(Camada(f"{'sombra' if sombra else 'aguada'}-{i // 2}", rgba, rev, cam))
    rgba, a = _diff(q[-3], q[-2])
    rev, cam = revelar_traco(a)
    traco = Camada("traco", rgba, rev, cam)
    rgba, a = _diff(q[-2], q[-1])
    respingos = Camada("respingos", rgba, np.where(a > 0.02, 0.0, 2.0).astype(np.float32))
    # ordem de pintura: caneta, aguadas e sombras, sala por trás, respingos
    return papel, [traco] + out + [sala, respingos]


ROTEIRO = {  # segundos: (início, duração) por tipo de camada
    "traco": (0.4, 2.8), "aguada": 1.4, "sombra": 0.7, "sala": 1.8, "respingos": 0.2,
}


def tempos(camadas: list[Camada], escala: float = 1.0) -> list[tuple[float, float]]:
    """Janela de cada camada, uma depois da outra: a ferramenta (caneta ou pincel) é uma só."""
    out, t = [], 0.0
    for c in camadas:
        tipo = c.nome.split("-")[0]
        if tipo == "traco":
            ini, dur = ROTEIRO["traco"]
            ini, dur = ini * escala, dur * escala
            out.append((round(ini, 3), dur))
            t = ini + dur + 0.25  # o pincel só entra depois que a caneta sai
            continue
        else:
            ini, dur = t, ROTEIRO[tipo] * escala
        out.append((round(ini, 3), dur))
        t = ini + dur + 0.3  # a ferramenta sai (0.25 s) antes da próxima entrar
    return out


def exportar(camadas: list[Camada], papel: Image.Image, pasta: Path, escala: float = 1.0) -> dict:
    """Grava papel.jpg, <nome>.png (cor) e <nome>_rev.png (mapa) por camada; devolve o roteiro."""
    pasta.mkdir(parents=True, exist_ok=True)
    papel.save(pasta / "papel.jpg", quality=92)
    roteiro = []
    for c, (ini, dur) in zip(camadas, tempos(camadas, escala)):
        c.rgba.save(pasta / f"{c.nome}.png")
        # 0 = nunca pinta; pintado vai de 255 (primeiro) a ~15 (último): o HTML move um limiar de 1.0 a 0.03
        claro = np.where(c.revela > 1.5, 0, 255 * (0.06 + 0.94 * (1 - np.clip(c.revela, 0, 1))))
        Image.fromarray(claro.astype(np.uint8)).save(pasta / f"{c.nome}_rev.png")
        roteiro.append({"nome": c.nome, "inicio": ini, "duracao": dur,
                        "caminho": [[round(t, 4), round(x), round(y)] for t, x, y in c.caminho[::max(1, len(c.caminho) // 90)]]})
    return {"camadas": roteiro, "fim_pintura": max(r["inicio"] + r["duracao"] for r in roteiro)}


K = 40  # nitidez da borda molhada: a borda ocupa 1/K da duração da camada


def _svg_camadas(nomes: list[str]) -> str:
    """Uma <image> por camada, mascarada pelo próprio mapa com limiar animável (#lim-<nome>).
    A sala vai por baixo de tudo; o traço e os respingos por cima."""
    ordem = sorted(nomes, key=lambda n: {"sala": 0, "traco": 2, "respingos": 3}.get(n, 1))
    defs, imgs = [], []
    for n in ordem:
        defs.append(
            f'<filter id="f-{n}" x="0" y="0" width="1080" height="1920" filterUnits="userSpaceOnUse" color-interpolation-filters="sRGB">'
            f'<feColorMatrix type="matrix" values="0 0 0 0 1 0 0 0 0 1 0 0 0 0 1 1 0 0 0 0"/>'
            f'<feComponentTransfer><feFuncA id="lim-{n}" type="linear" slope="{K}" intercept="{-K}"/></feComponentTransfer></filter>'
            f'<mask id="m-{n}" maskUnits="userSpaceOnUse" x="0" y="0" width="1080" height="1920">'
            f'<image href="assets/{n}_rev.png" width="1080" height="1920" filter="url(#f-{n})"/></mask>')
        imgs.append(f'<image id="l-{n}" href="assets/{n}.png" width="1080" height="1920" mask="url(#m-{n})"/>')
    return "<defs>" + "".join(defs) + "</defs>" + "".join(imgs)


TEMPLATE = Path(__file__).parent / "hyperframes" / "story.html"


def projeto_story(etapas: list[Image.Image], titulo: str, credito: str, perfil, pasta: Path, seed: int = 57,
                  escala: float = 1.0, parado: float = 3.6) -> Path:
    """Monta um projeto HyperFrames pronto para `hyperframes render` em `pasta`.
    escala encurta a pintura (Reels com várias peças: ~0.6); parado = segundos depois da pintura (texto + pausa)."""
    papel, camadas = camadas_aquarela(etapas, seed)
    assets = pasta / "assets"
    rot = exportar(camadas, papel, assets, escala)
    (assets / "fonts").mkdir(exist_ok=True)
    fontes = {}
    for papel_fonte in ("titulo", "apoio"):
        src = Path(perfil.fontes.get(papel_fonte) or perfil.fontes["titulo"])
        shutil.copy(src, assets / "fonts" / src.name)
        fontes[papel_fonte] = f"assets/fonts/{src.name}"
    logo = ""
    if perfil.logo and Path(perfil.logo).exists():
        shutil.copy(perfil.logo, assets / "logo.png")
        logo = "assets/logo.png"
    texto = (perfil.cores or {}).get("texto", "#1c1c1c")
    html = TEMPLATE.read_text()
    for k, v in {"__CAMADAS__": _svg_camadas([c["nome"] for c in rot["camadas"]]),
                 "__DURACAO__": f"{rot['fim_pintura'] + parado:.2f}", "__ROTEIRO__": json.dumps(rot), "__TITULO__": _html.escape(titulo), "__CREDITO__": _html.escape(credito),
                 "__FONTE_TITULO__": fontes["titulo"], "__FONTE_APOIO__": fontes["apoio"],
                 "__LOGO__": logo, "__TINTA__": texto}.items():
        html = html.replace(k, v)
    (pasta / "index.html").write_text(html)
    return pasta
