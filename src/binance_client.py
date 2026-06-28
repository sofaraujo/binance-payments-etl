"""
Capa de EXTRACCIÓN: cliente autenticado de la API de Binance Pay.

Implementa la firma HMAC-SHA256 que exige Binance, la paginación por día y la
recuperación de histórico. Equivale a la lógica usada en producción para
ingerir transacciones de pago (Binance Pay) de un exchange.
"""
import hashlib
import hmac
import time
import urllib.parse
from datetime import datetime, timedelta

import pytz
import requests
from dateutil.relativedelta import relativedelta

from . import config as cfg

REQUEST_TIMEOUT = 10


def get_current_time_ms() -> int:
    """Devuelve la hora UTC actual como timestamp en milisegundos."""
    utc_now = datetime.utcnow().replace(tzinfo=pytz.utc)
    return int(utc_now.timestamp() * 1000)


def _sign(query_string: str) -> str:
    """Firma la query string con HMAC-SHA256 usando el API secret."""
    return hmac.new(
        cfg.BINANCE_API_SECRET.encode("utf-8"),
        msg=query_string.encode("utf-8"),
        digestmod=hashlib.sha256,
    ).hexdigest()


def _build_request_url(start_time: int, limit: int) -> str:
    """Construye la URL firmada para consultar transacciones de pago."""
    params = {
        "startTime": start_time,
        "limit": limit,
        "timestamp": round(time.time() * 1000),
    }
    query_string = urllib.parse.urlencode(params)
    signature = _sign(query_string)
    return f"{cfg.BINANCE_BASE_URL}{cfg.BINANCE_PAY_PATH}?{query_string}&signature={signature}"


def get_transactions_day(start_time: int) -> list[dict]:
    """
    Recupera las transacciones de pago a partir de `start_time` (ms), paginando
    hasta agotar el rango.

    Args:
        start_time: timestamp en milisegundos desde donde empezar.

    Returns:
        Lista de transacciones crudas (dicts tal como las devuelve Binance).
    """
    headers = {
        "Content-Type": "application/x-www-form-urlencoded",
        "X-MBX-APIKEY": cfg.BINANCE_API_KEY,
    }
    transactions: list[dict] = []

    while True:
        url = _build_request_url(start_time, cfg.PAGE_LIMIT)
        response = requests.get(url, headers=headers, timeout=REQUEST_TIMEOUT)
        result = response.json()

        data = result.get("data")
        if not data:
            break

        # Solo nuevas (estrictamente posteriores al cursor) para no duplicar.
        new_items = [item for item in data if item["transactionTime"] > start_time]
        transactions.extend(new_items)

        if len(data) < cfg.PAGE_LIMIT:
            break  # última página
        start_time = new_items[-1]["transactionTime"] + 1 if new_items else start_time + 1

    return transactions


def get_history(months: int) -> list[dict]:
    """
    Recorre día por día los últimos `months` meses y acumula todas las
    transacciones de pago.

    Returns:
        Lista de transacciones crudas de todo el periodo.
    """
    transactions: list[dict] = []
    end_date = datetime.now(pytz.utc) - timedelta(days=1)
    start_date = end_date - relativedelta(months=months)

    current = end_date
    while current >= start_date:
        day_start = current.replace(hour=0, minute=0, second=0, microsecond=0)
        start_time = int(day_start.timestamp() * 1000)
        transactions.extend(get_transactions_day(start_time))
        current -= timedelta(days=1)

    return transactions
