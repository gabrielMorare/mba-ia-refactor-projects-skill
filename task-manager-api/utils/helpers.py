"""Funções puras pequenas usadas por models e services."""
from datetime import datetime, timezone

PERCENT = 100
PERCENT_DECIMALS = 2


def utc_now():
    """Hora UTC sem fuso, no mesmo formato que as colunas DateTime já gravam."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


def format_date(date_value):
    if date_value:
        return str(date_value)
    return None


def calculate_percentage(part, total):
    if total == 0:
        return 0
    return round((part / total) * PERCENT, PERCENT_DECIMALS)
