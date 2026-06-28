"""
Capa de TRANSFORMACIÓN: normaliza, anonimiza y deduplica.

La API de Binance Pay devuelve datos personales del pagador (nombre, email,
teléfono, accountId). En un pipeline real esos campos se guardan cifrados o
seudonimizados según la política de datos. Aquí los seudonimizamos con un hash
SHA-256 truncado para no almacenar PII en claro.
"""
import hashlib
from datetime import datetime, timezone

import pandas as pd


def _pseudonymize(value: str | None) -> str | None:
    """Hash SHA-256 truncado (seudonimización estable, no reversible)."""
    if value is None or value == "":
        return None
    return hashlib.sha256(str(value).encode("utf-8")).hexdigest()[:16]


def parse_transaction(item: dict) -> dict:
    """Aplana una transacción cruda de Binance a un registro estructurado."""
    payer = item.get("payerInfo", {})
    tx_time = datetime.fromtimestamp(item["transactionTime"] / 1000.0, tz=timezone.utc)
    return {
        "order_id": str(item["orderId"]),
        "transaction_id": str(item.get("transactionId", "")),
        "transaction_time": tx_time,
        "amount": float(item["amount"]),
        "wallet_type": item.get("walletType"),
        "note": item.get("note"),
        "uid": str(item.get("uid", "")),
        "counterparty_id": str(item.get("counterpartyId", "")),
        # PII seudonimizada
        "payer_name_hash": _pseudonymize(payer.get("name")),
        "payer_email_hash": _pseudonymize(payer.get("email")),
        "payer_account_hash": _pseudonymize(payer.get("accountId")),
        "loaded_at": datetime.now(timezone.utc),
    }


def to_dataframe(raw_transactions: list[dict]) -> pd.DataFrame:
    """
    Convierte transacciones crudas en un DataFrame limpio y deduplicado.

    - Aplana cada registro con `parse_transaction`.
    - Elimina duplicados por `order_id` (clave de negocio).
    """
    if not raw_transactions:
        return pd.DataFrame()

    records = [parse_transaction(item) for item in raw_transactions]
    df = pd.DataFrame(records)
    df = df.drop_duplicates(subset=["order_id"], keep="last")
    return df.reset_index(drop=True)
