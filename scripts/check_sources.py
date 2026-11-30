"""Testa cada fonte do sources.json (inclusive as desativadas) e mostra quantos itens retornam.

Uso:  python scripts/check_sources.py
"""
import _bootstrap  # noqa: F401

from app.collectors import collect_source
from app.collectors.base import load_sources
from app.config.settings import get_settings


def main() -> None:
    sources = load_sources(get_settings().sources_file, only_enabled=False)
    for source in sources:
        flag = "ativa " if source.get("enabled", True) else "inativa"
        try:
            items = collect_source(source)
            status = f"OK    {len(items):3d} itens"
        except Exception as exc:
            status = f"FALHA {exc}"
        print(f"[{flag}] {source['name']:<32} {status}")


if __name__ == "__main__":
    main()
