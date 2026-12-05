"""Perfil de cliente: clientes/<cliente>/perfil.md (frontmatter YAML + texto de marca, tom e persona)."""
from dataclasses import dataclass
from pathlib import Path

import yaml

from pauta import REPO

FALLBACK_FONTE = REPO / "fontes/CormorantGaramond-Regular.ttf"  # OFL, vem no repositório


@dataclass
class Perfil:
    cliente: str
    nome: str
    fontes: dict[str, Path]
    logo: Path | None
    estilos_permitidos: list[str]
    saida: str          # modelo com {AAAA-MM}
    cores: dict[str, str]
    texto: str
    assinatura: str = ""


def _caminho(v: str) -> Path:
    """Caminho absoluto ou ~ como está; relativo vale a partir da raiz do repositório."""
    p = Path(v).expanduser()
    return p if p.is_absolute() else REPO / p


def carregar_perfil(cliente: str, raiz: Path = REPO / "clientes") -> Perfil:
    bruto = (raiz / cliente / "perfil.md").read_text(encoding="utf-8")
    _, fm, corpo = bruto.split("---", 2)
    d = yaml.safe_load(fm)
    fontes = {k: (_caminho(v) if v and _caminho(v).exists() else FALLBACK_FONTE) for k, v in (d.get("fontes") or {}).items()}
    logo = _caminho(d["logo"]) if d.get("logo") and _caminho(d["logo"]).exists() else None
    saida = str(d.get("saida") or "")
    partes = Path(saida).parts
    if not saida or (len(partes) > 2 and partes[1] == "Volumes" and not Path(*partes[:3]).exists()):
        saida = str(REPO / "saida" / cliente / "{AAAA-MM}")  # HD do cliente desmontado
    return Perfil(cliente, d.get("nome", cliente), fontes, logo, list(d.get("estilos_permitidos") or []),
                  saida, dict(d.get("cores") or {}), corpo, str(d.get("assinatura") or ""))


def pasta_do_mes(perfil: Perfil, ano: int, mes: int) -> Path:
    return Path(perfil.saida.replace("{AAAA-MM}", f"{ano:04d}-{mes:02d}"))
