"""Calendário em dias alternados com datas especiais."""
import csv
from datetime import date, timedelta
from pathlib import Path

COLUNAS = ["data", "formato", "tema", "produto", "designer", "estilo", "foto_ou_ilustracao", "story_1", "story_2"]


def dias_de_post(inicio: date, fim: date, especiais: list[date]) -> list[date]:
    """Um dia sim, um dia não. Data especial sempre entra; se cair num dia de folga, a alternância recomeça nela."""
    esp = {e for e in especiais if inicio <= e <= fim}
    dias, d = [], inicio
    while d <= fim:
        dias.append(d)
        prox = d + timedelta(days=2)
        meio = d + timedelta(days=1)
        d = meio if meio in esp else prox
    return dias


def escrever_calendario(posts: list[dict], pasta: Path) -> tuple[Path, Path]:
    pasta.mkdir(parents=True, exist_ok=True)
    cs, md = pasta / "calendario.csv", pasta / "calendario.md"
    with cs.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLUNAS, extrasaction="ignore")
        w.writeheader()
        w.writerows({c: p.get(c, "") for c in COLUNAS} for p in posts)
    linhas = ["| " + " | ".join(COLUNAS) + " |", "|" + "---|" * len(COLUNAS)]
    linhas += ["| " + " | ".join(str(p.get(c, "")).replace("|", "/") for c in COLUNAS) + " |" for p in posts]
    md.write_text("# Calendário\n\n" + "\n".join(linhas) + "\n", encoding="utf-8")
    return md, cs
