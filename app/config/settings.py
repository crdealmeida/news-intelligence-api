"""Configurações centrais da aplicação (lidas do .env)."""
from functools import lru_cache
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parents[2]
# Também exporta o .env para o ambiente do processo, para bibliotecas que leem variáveis
# diretamente (ex.: HF_HUB_OFFLINE, do Hugging Face). Variáveis já definidas no sistema prevalecem.
load_dotenv(BASE_DIR / ".env")


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env", env_file_encoding="utf-8", extra="ignore"
    )

    # Aplicação
    app_name: str = "News Intelligence API"
    app_version: str = "0.1.0"
    log_level: str = "INFO"

    # Banco de dados (SQLite por padrão; troque por PostgreSQL em produção)
    database_url: str = f"sqlite:///{(BASE_DIR / 'data' / 'news.db').as_posix()}"

    # Fontes
    sources_file: Path = BASE_DIR / "app" / "config" / "sources.json"

    # Coleta
    http_timeout: float = 15.0
    http_user_agent: str = "NewsIntelligenceBot/0.1 (+uso-pessoal)"
    max_items_per_source: int = 30
    collect_window_hours: int = 24
    full_text_enabled: bool = False  # baixa a matéria inteira (mais lento)
    max_content_chars: int = 2000  # guarda só um trecho (direitos autorais)

    # Agrupamento / ranking
    cluster_distance_threshold: float = 0.85  # 0 = idêntico, 1 = nada em comum (ajuste conforme os resultados)
    embedding_backend: str = "tfidf"  # "tfidf" ou "sbert" (sentence-transformers)
    sbert_model: str = "paraphrase-multilingual-MiniLM-L12-v2"
    top_n_topics: int = 10
    min_news_per_topic: int = 1
    min_sources_per_topic: int = 2  # exige 2+ portais: 1 só fonte não é tendência
    recency_half_life_hours: float = 12.0
    weight_sources: float = 0.35
    weight_recency: float = 0.30
    weight_volume: float = 0.20
    weight_relevance: float = 0.15

    # IA para resumos (opcional: sem chave usa resumo extrativo local)
    openai_api_key: Optional[str] = None
    openai_model: str = "gpt-4o-mini"

    # Agendamento automático
    scheduler_enabled: bool = False
    collect_interval_minutes: int = 60


@lru_cache
def get_settings() -> Settings:
    return Settings()
