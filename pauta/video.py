"""Reels "sendo pintado": etapas da pintura em fusão, arte final parada 3 s, cartela no fim."""
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from pauta.diagramar import MARGEM, _encaixar, _escrever, _hex, _logo
from pauta.perfil import Perfil

FPS = 30


def cartela(perfil: Perfil, linhas: list[str], tamanho=(1080, 1920)) -> Image.Image:
    img = Image.new("RGB", tamanho, _hex(perfil.cores.get("fundo"), (250, 246, 238)))
    d = ImageDraw.Draw(img)
    caixas = []
    _logo(img, perfil, int(tamanho[1] * 0.38), 360, caixas)
    y = int(tamanho[1] * 0.52)
    cor = _hex(perfil.cores.get("texto"))
    for i, ln in enumerate(linhas + ([perfil.assinatura] if perfil.assinatura else [])):
        fonte = perfil.fontes["titulo" if i == 0 else "apoio"]
        tams = range(64, 35, -4) if i == 0 else range(30, 19, -2)
        enc = _encaixar(d, ln, fonte, tams, tamanho[0] - 2 * MARGEM, 2)
        if enc is None:
            raise ValueError(f"texto longo demais para a cartela: encurte '{ln}'")
        y = _escrever(d, enc[1], enc[0], enc[2], y, tamanho[0], cor, caixas) + (26 if i == 0 else 14)
    img.info["caixas"] = caixas
    return img


def campo_pincel(W: int, H: int, seed: int = 0, faixa: int = 90, diagonal: bool = False) -> np.ndarray:
    """Ordem em que cada pixel recebe tinta (0..1): pinceladas em faixas horizontais, esquerda para direita,
    de cima para baixo, com borda irregular. diagonal=True: varredura única em diagonal (traço de caneta)."""
    rng = np.random.default_rng(seed)
    pequeno = rng.random((H // 40 + 2, W // 40 + 2)).astype(np.float32)
    ruido = np.asarray(Image.fromarray((pequeno * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC), np.float32) / 255
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    if diagonal:
        campo = (x / W + y / H) / 2 + 0.06 * (ruido - 0.5)
    else:
        n = max(1, H // faixa)
        oscila = 0.35 * faixa * np.sin(x / W * np.pi * 2 + seed)  # faixa ondula como pincel
        banda = np.clip(((y + oscila) // faixa), 0, n - 1)
        sentido = np.where(banda % 2 == 0, x / W, 1 - x / W)  # vai e volta
        campo = (banda + sentido) / n + 0.035 * (ruido - 0.5)
    campo -= campo.min()
    return campo / campo.max()


def revelar(a: np.ndarray, b: np.ndarray, t: float, campo: np.ndarray, borda: float = 0.025) -> np.ndarray:
    """Quadro no instante t (0..1): onde o pincel já passou mostra b, com borda molhada suave."""
    alfa = np.clip((t * (1 + 2 * borda) - borda - campo) / borda + 0.5, 0, 1)[..., None]
    return a * (1 - alfa) + b * alfa


def video_pintando(etapas: list[Image.Image], final: Image.Image, cartela_img: Image.Image, saida: Path,
                   segundos: float = 13.0) -> Path:
    """Uma peça: pintura, arte final parada 3 s, cartela 2 s."""
    return video_sequencia([(etapas, final)], cartela_img, saida, pintura=segundos - 5, parado=3.0)


def video_sequencia(pecas: list[tuple[list[Image.Image], Image.Image]], cartela_img: Image.Image, saida: Path,
                    pintura: float = 7.0, parado: float = 1.5) -> Path:
    """Várias peças pintadas uma depois da outra (etapas em fusão, final parado), cartela 2 s no fim."""
    W, H = pecas[0][1].size
    arr = lambda im: np.asarray(im.convert("RGB").resize((W, H)), np.float32)
    fim = arr(cartela_img)
    fusao = int(0.3 * FPS)
    saida.parent.mkdir(parents=True, exist_ok=True)
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
           "-i", "-", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-movflags", "+faststart", str(saida)]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    emitir = lambda q: proc.stdin.write(np.clip(q, 0, 255).astype(np.uint8).tobytes())
    for k, (etapas, final) in enumerate(pecas):
        quadros = [arr(e) for e in etapas] + [arr(final)]
        prox = arr(pecas[k + 1][0][0]) if k + 1 < len(pecas) else fim
        por = max(1, int(pintura * FPS) // max(1, len(quadros) - 1))
        for j, (a, b) in enumerate(zip(quadros, quadros[1:])):
            if j == len(quadros) - 2:  # título e logo entram em fusão, não a pincel
                for f in range(por):
                    t = min(1.0, f / max(1, fusao * 2))
                    emitir(a * (1 - t) + b * t)
                continue
            traco = j == len(quadros) - 3  # traço de caneta por cima: varredura diagonal
            campo = campo_pincel(W, H, seed=k * 10 + j, diagonal=traco)
            mudou = np.abs(a - b).max(2) > 4  # pincel só percorre o que muda nesta etapa
            if mudou.any():
                lo, hi = campo[mudou].min(), campo[mudou].max()
                campo = np.clip((campo - lo) / max(hi - lo, 1e-6), 0, 1)
            for f in range(por):
                t = f / max(1, por - 1)
                emitir(revelar(a, b, t * t * (3 - 2 * t), campo))  # acelera e assenta suave
        for _ in range(int(parado * FPS) - fusao):
            emitir(quadros[-1])
        for f in range(fusao):
            emitir(quadros[-1] * (1 - f / fusao) + prox * (f / fusao))
    for _ in range(2 * FPS):
        emitir(fim)
    proc.stdin.close()
    if proc.wait():
        raise RuntimeError(f"ffmpeg falhou ao gerar {saida}")
    return saida
