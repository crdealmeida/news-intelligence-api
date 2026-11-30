"""Tipos e utilitários compartilhados pelos coletores."""
import json
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from app.core.exceptions import SourceConfigError


@dataclass
class RawArticle:
    """Notícia crua, ainda não persistida."""

    title: str
    url: str
    source: str
    category: Optional[str] = None
    content: Optional[str] = None
    published_at: Optional[datetime] = None  # UTC ingênuo
    prominence: float = 0.5  # 1.0 = primeira posição do feed
    extra: Dict[str, Any] = field(default_factory=dict)


def load_sources(path: Path, only_enabled: bool = True) -> List[Dict[str, Any]]:
    """Lê o sources.json e valida o mínimo necessário."""
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise SourceConfigError(f"Arquivo de fontes não encontrado: {path}") from exc
    except json.JSONDecodeError as exc:
        raise SourceConfigError(f"JSON inválido em {path}: {exc}") from exc

    sources = data.get("sources")
    if not isinstance(sources, list):
        raise SourceConfigError("sources.json precisa ter a chave 'sources' (lista).")

    valid = []
    for item in sources:
        if not all(k in item for k in ("name", "type", "url")):
            raise SourceConfigError(f"Fonte inválida (faltam name/type/url): {item}")
        if only_enabled and not item.get("enabled", True):
            continue
        valid.append(item)
    return valid
