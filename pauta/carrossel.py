"""Carrossel de fotos puras de um projeto: recorte 4:5, sem intervenção gráfica."""
from pathlib import Path

from PIL import Image, ImageOps

EXTENSOES = {".jpg", ".jpeg", ".png", ".tif", ".tiff", ".webp"}
TAMANHO = (1080, 1350)
MAX_SLIDES, MIN_SLIDES = 10, 3  # mínimo de 3 cards: regra do usuário (2026-12-02)


def _data_exif(p: Path) -> str:
    try:
        return str(Image.open(p).getexif().get_ifd(0x8769).get(0x9003) or "")  # DateTimeOriginal
    except Exception:
        return ""


def listar_fotos(pasta: Path) -> list[Path]:
    """Fotos da pasta em ordem de captura (EXIF), depois por nome. RAW e HEIC ficam de fora."""
    fotos = [p for p in Path(pasta).iterdir() if p.suffix.lower() in EXTENSOES and not p.name.startswith(".")]
    return sorted(fotos, key=lambda p: (_data_exif(p), p.name.lower()))


def dividir(fotos: list, posts: int) -> list[list]:
    """Divide em `posts` carrosséis consecutivos e equilibrados (3 a 10 fotos cada)."""
    if len(fotos) > MAX_SLIDES * posts:
        raise ValueError(f"{len(fotos)} fotos não cabem em {posts} carrosséis de até {MAX_SLIDES}: escolha as melhores antes")
    if len(fotos) < MIN_SLIDES * posts:
        raise ValueError(f"{len(fotos)} fotos são poucas para {posts} carrosséis de pelo menos {MIN_SLIDES}")
    base, resto = divmod(len(fotos), posts)
    grupos, i = [], 0
    for k in range(posts):
        n = base + (1 if k < resto else 0)
        grupos.append(fotos[i:i + n])
        i += n
    return grupos


def conferir_grupos(grupos: list[list]) -> None:
    """Cada carrossel tem de 3 a 10 cards."""
    for i, g in enumerate(grupos, 1):
        if not MIN_SLIDES <= len(g) <= MAX_SLIDES:
            raise ValueError(f"carrossel {i} com {len(g)} cards: precisa de {MIN_SLIDES} a {MAX_SLIDES}")


def exportar_carrossel(fotos: list[Path], pasta: Path, prefixo: str) -> list[Path]:
    """Recorta cada foto no centro para 4:5 (1080x1350) e salva JPEG 95 com o perfil de cor original."""
    pasta.mkdir(parents=True, exist_ok=True)
    saidas = []
    for n, f in enumerate(fotos, 1):
        im = Image.open(f)
        icc = im.info.get("icc_profile")
        im = ImageOps.fit(ImageOps.exif_transpose(im).convert("RGB"), TAMANHO, Image.LANCZOS)
        out = pasta / f"{prefixo}_{n:02d}.jpg"
        im.save(out, quality=95, subsampling=0, **({"icc_profile": icc} if icc else {}))
        saidas.append(out)
    return saidas
