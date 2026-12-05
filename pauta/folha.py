"""Folha de contato: todas as peças do mês numa imagem, para revisar de uma vez."""
from pathlib import Path

from PIL import Image, ImageDraw


def folha_de_contato(pecas: list[Path], saida: Path, colunas: int = 6, larg: int = 270) -> Path:
    thumbs = []
    for p in sorted(pecas):
        im = Image.open(p).convert("RGB")
        im.thumbnail((larg, larg * 2))
        thumbs.append((p.stem, im))
    alt = max((t.height for _, t in thumbs), default=larg) + 30
    linhas = max(1, -(-len(thumbs) // colunas))
    folha = Image.new("RGB", (colunas * (larg + 20) + 20, linhas * (alt + 20) + 20), "white")
    d = ImageDraw.Draw(folha)
    for i, (nome, t) in enumerate(thumbs):
        x, y = 20 + (i % colunas) * (larg + 20), 20 + (i // colunas) * (alt + 20)
        folha.paste(t, (x, y))
        d.text((x, y + t.height + 6), nome[:40], fill=(60, 60, 60))
    folha.save(saida, quality=88)
    return saida
