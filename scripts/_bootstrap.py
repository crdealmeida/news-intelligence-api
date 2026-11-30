"""Garante que a raiz do projeto esteja no sys.path ao rodar os scripts diretamente."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
