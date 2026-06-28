-- Esquema de la tabla destino del pipeline (PostgreSQL).
-- SQLAlchemy lo crea automáticamente; este archivo documenta el DDL de forma
-- explícita y sirve para inicializar la base manualmente si se prefiere.

CREATE TABLE IF NOT EXISTS binance_payments (
    order_id            TEXT PRIMARY KEY,            -- clave de negocio (idempotencia)
    transaction_id      TEXT,
    transaction_time    TIMESTAMP NOT NULL,
    amount              NUMERIC(18, 2) NOT NULL,
    wallet_type         TEXT,
    note                TEXT,
    uid                 TEXT,
    counterparty_id     TEXT,
    payer_name_hash     TEXT,                        -- PII seudonimizada (SHA-256)
    payer_email_hash    TEXT,
    payer_account_hash  TEXT,
    loaded_at           TIMESTAMP NOT NULL DEFAULT NOW()
);

-- Índice para acelerar la consulta del último timestamp (carga incremental)
-- y los reportes por fecha.
CREATE INDEX IF NOT EXISTS idx_payments_tx_time
    ON binance_payments (transaction_time);
