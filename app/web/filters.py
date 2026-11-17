"""Filtros Jinja personalizados."""

from datetime import datetime, timezone, timedelta


# Fuso fixo America/Sao_Paulo (UTC-3) — Brasil não tem horário de verão desde 2019
BR_TZ = timezone(timedelta(hours=-3), "America/Sao_Paulo")


def fmt_br(dt: datetime | None) -> str:
    """
    Converte datetime UTC (naive ou aware) para 'DD/MM/YYYY HH:mm' no fuso America/Sao_Paulo (UTC-3).

    - Se dt é None: retorna string vazia
    - Se dt é naive (sem tzinfo): assume UTC (comportamento do SQLite)
    - Se dt é aware: converte para UTC-3
    """
    if dt is None:
        return ""

    # Se naive, assume UTC (SQLite retorna naive UTC)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)

    return dt.astimezone(BR_TZ).strftime("%d/%m/%Y %H:%M")