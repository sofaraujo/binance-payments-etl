"""
Orquestador del pipeline ETL: Extract → Transform → Load.

Uso:
    # Demo end-to-end con datos sintéticos (no requiere credenciales):
    python -m src.main --source demo

    # Carga incremental contra Binance real (lee solo lo nuevo):
    python -m src.main --source binance

    # Carga completa de histórico (HISTORY_MONTHS meses):
    python -m src.main --source binance --full
"""
import argparse
import logging

from . import binance_client, config as cfg, demo_data, load, transform

logging.basicConfig(
    level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s"
)
logger = logging.getLogger("etl")


def extract(source: str, full: bool) -> list[dict]:
    """Selecciona la fuente y devuelve transacciones crudas."""
    if source == "demo":
        logger.info("Generando datos sintéticos (modo demo)...")
        return demo_data.generate_raw_transactions()

    engine = load.get_engine()
    if full:
        logger.info("Carga completa: %s meses de histórico de Binance.", cfg.HISTORY_MONTHS)
        return binance_client.get_history(cfg.HISTORY_MONTHS)

    last_ms = load.get_last_transaction_time(engine)
    if last_ms is None:
        logger.info("Tabla vacía → primera carga: %s meses.", cfg.HISTORY_MONTHS)
        return binance_client.get_history(cfg.HISTORY_MONTHS)

    logger.info("Carga incremental desde el último registro cargado.")
    return binance_client.get_transactions_day(last_ms)


def run(source: str, full: bool) -> int:
    """Ejecuta el pipeline completo y devuelve el número de filas cargadas."""
    raw = extract(source, full)
    logger.info("Extraídas %d transacciones crudas.", len(raw))

    df = transform.to_dataframe(raw)
    logger.info("Transformadas a %d filas únicas (deduplicadas por order_id).", len(df))

    engine = load.get_engine()
    n = load.upsert(engine, df)
    logger.info("Cargadas/actualizadas %d filas en '%s'.", n, cfg.TABLE_NAME)
    return n


def main() -> None:
    parser = argparse.ArgumentParser(description="Binance Pay → SQL ETL")
    parser.add_argument(
        "--source",
        choices=["binance", "demo"],
        default="demo",
        help="Fuente de datos (default: demo).",
    )
    parser.add_argument(
        "--full",
        action="store_true",
        help="Forzar carga completa de histórico en vez de incremental.",
    )
    args = parser.parse_args()
    run(args.source, args.full)


if __name__ == "__main__":
    main()
