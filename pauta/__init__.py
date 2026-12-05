"""Pauta: planejamento e produção do social media mensal por cliente."""
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
_VENDOR = REPO / "vendor" / "claude-drawing" / "lib"
if str(_VENDOR) not in sys.path:  # a biblioteca vendorizada usa imports planos (from core import ...)
    sys.path.insert(0, str(_VENDOR))
