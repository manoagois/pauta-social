"""Portão anti-slide (ideia do huashu-art-motion): um vídeo "sendo pintado" não pode ficar parado.

Mede, a 10 quadros por segundo, quanto da imagem muda de um quadro para o outro. Reprova se,
fora da pausa final, houver um trecho parado longo ou pouco tempo com movimento de verdade.
"""
import subprocess
from pathlib import Path

import numpy as np

W, H, FPS = 108, 192, 10
MUDOU = 6 / 255      # diferença mínima para um pixel contar como mudado
MEXENDO = 0.0005     # fração mínima de pixels mudados (≈10 px): um contorno fino sendo traçado já conta


def movimento(quadros: np.ndarray) -> np.ndarray:
    """quadros: (N, H, W) float 0..1 -> fração de pixels que mudou em cada passo (N-1)."""
    return (np.abs(np.diff(quadros, axis=0)) > MUDOU).mean(axis=(1, 2))


def avaliar(mov: np.ndarray, fps: int = FPS, pausa_final: float = 3.0,
            parado_max: float = 1.5, ativo_min: float = 0.6) -> dict:
    corte = max(0, len(mov) - int(pausa_final * fps))
    m = mov[:corte] > MEXENDO
    maior = atual = 0
    for v in m:
        atual = 0 if v else atual + 1
        maior = max(maior, atual)
    r = {"parado_max_s": round(maior / fps, 2), "ativo": round(float(m.mean()) if len(m) else 0.0, 2)}
    r["ok"] = r["parado_max_s"] <= parado_max and r["ativo"] >= ativo_min
    return r


def conferir_video(video: Path, **kw) -> dict:
    bruto = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(video), "-vf", f"fps={FPS},scale={W}:{H}",
                            "-f", "rawvideo", "-pix_fmt", "gray", "-"], check=True, capture_output=True).stdout
    q = np.frombuffer(bruto, np.uint8).reshape(-1, H, W).astype(np.float32) / 255
    return avaliar(movimento(q), **kw)
