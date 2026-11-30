"""Utilitários de data/hora. Banco guarda UTC 'ingênuo'; 'hoje' segue Brasília (UTC-3)."""
from datetime import date, datetime, timedelta, timezone
from time import struct_time
from typing import Optional, Tuple

BRT = timezone(timedelta(hours=-3))  # Brasil não tem horário de verão desde 2019


def utcnow() -> datetime:
    """UTC sem tzinfo (formato usado no banco)."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


def today_brt() -> date:
    return datetime.now(BRT).date()


def struct_to_utc(value: Optional[struct_time]) -> Optional[datetime]:
    if not value:
        return None
    return datetime(*value[:6])  # feedparser já entrega em UTC


def parse_iso(value: Optional[str]) -> Optional[datetime]:
    if not value:
        return None
    try:
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    if dt.tzinfo:
        dt = dt.astimezone(timezone.utc).replace(tzinfo=None)
    return dt


def brt_day_bounds_utc(day: date) -> Tuple[datetime, datetime]:
    """Início/fim (UTC ingênuo) de um dia civil em Brasília."""
    start = datetime(day.year, day.month, day.day) + timedelta(hours=3)
    return start, start + timedelta(days=1)
