"""Configuração de logging (console + arquivo logs/app.log)."""
import logging
from logging.handlers import RotatingFileHandler

from app.config.settings import BASE_DIR, get_settings


def setup_logging() -> None:
    settings = get_settings()
    log_dir = BASE_DIR / "logs"
    log_dir.mkdir(exist_ok=True)
    fmt = logging.Formatter("%(asctime)s | %(levelname)-8s | %(name)s | %(message)s")

    root = logging.getLogger()
    root.setLevel(settings.log_level.upper())
    if any(getattr(h, "_nia", False) for h in root.handlers):
        return  # já configurado

    console = logging.StreamHandler()
    console.setFormatter(fmt)
    console._nia = True  # type: ignore[attr-defined]
    file_handler = RotatingFileHandler(
        log_dir / "app.log", maxBytes=2_000_000, backupCount=3, encoding="utf-8"
    )
    file_handler.setFormatter(fmt)
    file_handler._nia = True  # type: ignore[attr-defined]
    root.addHandler(console)
    root.addHandler(file_handler)
    for noisy in ("httpx", "httpx2", "httpcore", "huggingface_hub", "sentence_transformers"):
       logging.getLogger(noisy).setLevel(logging.WARNING)
