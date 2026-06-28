-- Consultas analíticas de ejemplo sobre la tabla cargada por el ETL.
-- Demuestran agregaciones, CTEs y funciones de ventana (PostgreSQL).

-- 1) Volumen y número de transacciones por día.
SELECT
    DATE(transaction_time)        AS dia,
    COUNT(*)                      AS num_transacciones,
    SUM(amount)                   AS volumen_total,
    ROUND(AVG(amount), 2)         AS ticket_promedio
FROM binance_payments
GROUP BY DATE(transaction_time)
ORDER BY dia DESC;


-- 2) Top 10 contrapartes por volumen acumulado.
SELECT
    counterparty_id,
    COUNT(*)        AS num_transacciones,
    SUM(amount)     AS volumen_total
FROM binance_payments
GROUP BY counterparty_id
ORDER BY volumen_total DESC
LIMIT 10;


-- 3) Volumen mensual con media móvil de 3 meses (CTE + función de ventana).
WITH volumen_mensual AS (
    SELECT
        DATE_TRUNC('month', transaction_time) AS mes,
        SUM(amount)                           AS volumen
    FROM binance_payments
    GROUP BY DATE_TRUNC('month', transaction_time)
)
SELECT
    mes,
    volumen,
    ROUND(
        AVG(volumen) OVER (
            ORDER BY mes
            ROWS BETWEEN 2 PRECEDING AND CURRENT ROW
        ), 2
    ) AS media_movil_3m,
    SUM(volumen) OVER (ORDER BY mes) AS volumen_acumulado
FROM volumen_mensual
ORDER BY mes;


-- 4) Distribución de transacciones por tipo de wallet (participación %).
SELECT
    wallet_type,
    COUNT(*)                                              AS num_transacciones,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2)    AS porcentaje
FROM binance_payments
GROUP BY wallet_type
ORDER BY num_transacciones DESC;
