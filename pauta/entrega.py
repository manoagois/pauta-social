"""Entrega: uma pasta por data com as peças do dia e legenda.txt (a partir de legendas.md)."""
import re
from pathlib import Path

PREFIXO = re.compile(r"^(\d{4}-\d{2}-\d{2})_(.+)$")


def _legendas(md: Path) -> dict[str, str]:
    if not md.exists():
        return {}
    blocos = re.split(r"^##\s+(\d{4}-\d{2}-\d{2})\s*$", md.read_text(encoding="utf-8"), flags=re.M)
    return {blocos[i]: blocos[i + 1].strip() + "\n" for i in range(1, len(blocos), 2)}


def organizar_entrega(pasta_mes: Path) -> list[Path]:
    """Move <AAAA-MM-DD>_<nome> para <AAAA-MM-DD>/<nome> e escreve legenda.txt de cada dia. Pode rodar de novo."""
    pasta_mes = Path(pasta_mes)
    for f in sorted(pasta_mes.iterdir()):
        m = PREFIXO.match(f.name)
        if f.is_file() and m:
            dia = pasta_mes / m.group(1)
            dia.mkdir(exist_ok=True)
            f.rename(dia / m.group(2))
    for data, texto in _legendas(pasta_mes / "legendas.md").items():
        (pasta_mes / data).mkdir(exist_ok=True)
        (pasta_mes / data / "legenda.txt").write_text(texto, encoding="utf-8")
    return sorted(p for p in pasta_mes.iterdir() if p.is_dir() and re.fullmatch(r"\d{4}-\d{2}-\d{2}", p.name))
