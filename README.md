# Binance Pay → SQL · Pipeline ETL

Pipeline ETL en Python que **extrae** transacciones de pago de la API de Binance
Pay (con autenticación HMAC-SHA256), las **transforma** (normaliza, seudonimiza
la información personal y deduplica) y las **carga** de forma incremental e
idempotente a una base de datos SQL, lista para análisis o BI.

> Adaptado de un pipeline que operé en producción para un exchange de cripto.
> La versión original cargaba a Azure Table Storage y gestionaba secretos con
> Azure Key Vault; esta versión de portafolio usa SQL y **datos sintéticos** para
> que cualquiera pueda clonarla y ejecutarla sin credenciales reales.

---

## ¿Qué demuestra este proyecto?

- **ETL end-to-end** con separación limpia Extract / Transform / Load.
- **Consumo de API REST autenticada**: firma HMAC-SHA256, paginación y manejo de histórico.
- **Carga incremental idempotente**: reejecutar no duplica (UPSERT por `order_id`).
- **Modelado SQL**: esquema relacional, índices y consultas analíticas (agregaciones, CTEs, funciones de ventana).
- **Buenas prácticas**: secretos en variables de entorno, privacidad por diseño (PII seudonimizada), código modular y documentado.

## Stack

| Capa | Tecnología |
|---|---|
| Lenguaje | Python 3.10+ |
| Extracción | `requests`, `hmac`/`hashlib`, `pytz`, `python-dateutil` |
| Transformación | `pandas` |
| Carga | `SQLAlchemy` (SQLite o PostgreSQL) |
| Config / secretos | `python-dotenv` |

## Estructura

```
binance-payments-etl/
├── src/
│   ├── config.py          # Configuración desde variables de entorno
│   ├── binance_client.py  # EXTRACT: API de Binance (HMAC, paginación)
│   ├── transform.py       # TRANSFORM: parseo, seudonimización, dedup
│   ├── load.py            # LOAD: UPSERT incremental a SQL (SQLAlchemy)
│   ├── demo_data.py       # Generador de datos sintéticos (modo demo)
│   └── main.py            # Orquestador / CLI
├── sql/
│   ├── schema.sql         # DDL de la tabla destino
│   └── analytics.sql      # Consultas analíticas de ejemplo
├── docs/
│   └── architecture.md    # Diagrama y decisiones de diseño
├── data/                  # Salida local (gitignored)
├── .env.example
├── requirements.txt
└── README.md
```

## Cómo correrlo

### 1. Instalar dependencias

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate   |   Linux/Mac: source .venv/bin/activate
pip install -r requirements.txt
```

### 2. Probar en modo demo (sin credenciales)

Genera datos sintéticos y los carga a una base SQLite local (`data/payments.db`):

```bash
python -m src.main --source demo
```

Salida esperada (resumen):

```
... | INFO | Generando datos sintéticos (modo demo)...
... | INFO | Extraídas 200 transacciones crudas.
... | INFO | Transformadas a 200 filas únicas (deduplicadas por order_id).
... | INFO | Cargadas/actualizadas 200 filas en 'binance_payments'.
```

### 3. (Opcional) Correr contra Binance real

```bash
cp .env.example .env          # y completa BINANCE_API_KEY / BINANCE_API_SECRET
python -m src.main --source binance          # carga incremental
python -m src.main --source binance --full   # carga completa de histórico
```

### 4. Explorar los datos con SQL

Consulta rápida sobre la base SQLite del demo (portable):

```bash
python -c "import sqlite3; [print(r) for r in sqlite3.connect('data/payments.db').execute('SELECT wallet_type, COUNT(*), ROUND(SUM(amount),2) FROM binance_payments GROUP BY wallet_type ORDER BY 2 DESC')]"
```

El archivo [`sql/analytics.sql`](sql/analytics.sql) reúne consultas más completas
(agregaciones, CTEs y funciones de ventana). Están escritas para **PostgreSQL**
—usan `DATE_TRUNC`—, así que se ejecutan contra el destino de producción, no
contra la SQLite del demo.

## Esquema de la tabla `binance_payments`

| Columna | Tipo | Descripción |
|---|---|---|
| `order_id` | TEXT (PK) | Clave de negocio; garantiza idempotencia |
| `transaction_id` | TEXT | Id de transacción de Binance |
| `transaction_time` | TIMESTAMP | Fecha/hora de la transacción (UTC) |
| `amount` | NUMERIC | Monto |
| `wallet_type` | TEXT | Tipo de wallet origen |
| `note` | TEXT | Nota de la transacción |
| `uid`, `counterparty_id` | TEXT | Identificadores de las partes |
| `payer_*_hash` | TEXT | PII del pagador **seudonimizada** (SHA-256) |
| `loaded_at` | TIMESTAMP | Marca de carga |

## Autor

**Sofía Araujo** — Analista de datos · ETL / análisis cuantitativo
[LinkedIn](https://www.linkedin.com/in/sofia-araujo-blockchain/) · [GitHub](https://github.com/Sofaraujo)
