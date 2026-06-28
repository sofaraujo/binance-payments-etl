"""
Generador de datos SINTÉTICOS para correr el pipeline sin credenciales reales.

Produce transacciones con la misma forma que devuelve la API de Binance Pay,
pero con datos completamente ficticios. Permite que cualquiera clone el repo y
ejecute el ETL end-to-end (`--source demo`) sin acceso a Binance.
"""
import random
import time

_NAMES = ["Ana", "Luis", "María", "Carlos", "Sofía", "Diego", "Elena", "Jorge"]
_SURNAMES = ["García", "Hernández", "López", "Martínez", "Pérez", "Ramírez"]
_WALLETS = ["SPOT", "FUNDING", "CARD"]
_NOTES = ["payment", "withdrawal", "p2p", "transfer", ""]


def generate_raw_transactions(n: int = 200, seed: int = 42) -> list[dict]:
    """
    Genera `n` transacciones sintéticas con la estructura de Binance Pay.

    Args:
        n: número de transacciones a generar.
        seed: semilla para reproducibilidad.

    Returns:
        Lista de dicts con el mismo esquema que la API real (incl. payerInfo).
    """
    rng = random.Random(seed)
    now_ms = int(time.time() * 1000)
    day_ms = 24 * 60 * 60 * 1000

    transactions = []
    for i in range(n):
        name = f"{rng.choice(_NAMES)} {rng.choice(_SURNAMES)}"
        tx_time = now_ms - rng.randint(0, 180 * day_ms)  # últimos ~6 meses
        transactions.append(
            {
                "orderId": f"ord_{i:06d}",
                "transactionId": f"txn_{rng.randint(10**9, 10**10):d}",
                "transactionTime": tx_time,
                "amount": round(rng.uniform(5, 5000), 2),
                "walletType": rng.choice(_WALLETS),
                "note": rng.choice(_NOTES),
                "uid": str(rng.randint(10**7, 10**8)),
                "counterpartyId": str(rng.randint(10**7, 10**8)),
                "payerInfo": {
                    "name": name,
                    "type": "PERSONAL",
                    "email": f"{name.split()[0].lower()}{i}@example.com",
                    "accountId": str(rng.randint(10**8, 10**9)),
                    "phoneNumber": f"+52{rng.randint(10**9, 10**10)}",
                },
            }
        )
    return transactions
