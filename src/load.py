"""
Capa de CARGA: persiste a una base de datos SQL con upsert idempotente.

Usa SQLAlchemy, así que el mismo código corre contra SQLite (por defecto, cero
configuración) o PostgreSQL (vía DATABASE_URL). El upsert por `order_id`
garantiza que reejecutar el pipeline no duplique registros (carga incremental).

Nota: el pipeline original en producción cargaba a Azure Table Storage (NoSQL);
esta versión de portafolio usa SQL para destacar el modelado relacional.
"""
from datetime import datetime, timezone

import pandas as pd
from sqlalchemy import (
    Column,
    DateTime,
    Float,
    MetaData,
    String,
    Table,
    create_engine,
    func,
    select,
)
from sqlalchemy.engine import Engine

from . import config as cfg

metadata = MetaData()

payments_table = Table(
    cfg.TABLE_NAME,
    metadata,
    Column("order_id", String, primary_key=True),
    Column("transaction_id", String),
    Column("transaction_time", DateTime),
    Column("amount", Float),
    Column("wallet_type", String),
    Column("note", String),
    Column("uid", String),
    Column("counterparty_id", String),
    Column("payer_name_hash", String),
    Column("payer_email_hash", String),
    Column("payer_account_hash", String),
    Column("loaded_at", DateTime),
)


def get_engine() -> Engine:
    """Crea el engine de SQLAlchemy y asegura que la tabla exista."""
    engine = create_engine(cfg.DATABASE_URL)
    metadata.create_all(engine)
    return engine


def get_last_transaction_time(engine: Engine) -> int | None:
    """
    Devuelve el `transactionTime` (ms) más reciente ya cargado, para retomar la
    ingesta de forma incremental. None si la tabla está vacía.
    """
    with engine.connect() as conn:
        result = conn.execute(
            select(func.max(payments_table.c.transaction_time))
        ).scalar()
    if result is None:
        return None
    if isinstance(result, str):
        result = datetime.fromisoformat(result)
    return int(result.replace(tzinfo=timezone.utc).timestamp() * 1000)


def _upsert_statement(engine: Engine):
    """Devuelve un INSERT ... ON CONFLICT DO UPDATE según el dialecto."""
    dialect = engine.dialect.name
    if dialect == "postgresql":
        from sqlalchemy.dialects.postgresql import insert
    else:  # sqlite (y compatibles con ON CONFLICT)
        from sqlalchemy.dialects.sqlite import insert
    return insert


def upsert(engine: Engine, df: pd.DataFrame) -> int:
    """
    Inserta o actualiza filas por `order_id`. Devuelve el número de filas
    procesadas. Idempotente: reejecutar no duplica.
    """
    if df.empty:
        return 0

    insert = _upsert_statement(engine)
    records = df.to_dict(orient="records")

    with engine.begin() as conn:
        stmt = insert(payments_table).values(records)
        update_cols = {
            c.name: stmt.excluded[c.name]
            for c in payments_table.columns
            if c.name != "order_id"
        }
        stmt = stmt.on_conflict_do_update(
            index_elements=["order_id"], set_=update_cols
        )
        conn.execute(stmt)

    return len(records)
