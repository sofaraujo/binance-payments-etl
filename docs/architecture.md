# Arquitectura del pipeline

```
                    ┌──────────────────────────────────────────────┐
                    │                  EXTRACT                     │
   Binance Pay  ───▶│  binance_client.py                           │
   (REST API)       │  • Firma HMAC-SHA256 de cada request         │
                    │  • Paginación por día (límite 100/página)    │
                    │  • Histórico de N meses o carga incremental  │
                    └───────────────────┬──────────────────────────┘
                                        │ transacciones crudas (JSON)
                                        ▼
                    ┌──────────────────────────────────────────────┐
                    │                 TRANSFORM                    │
                    │  transform.py                                │
                    │  • Aplana a registros estructurados          │
                    │  • Seudonimiza PII del pagador (SHA-256)      │
                    │  • Deduplica por order_id                    │
                    └───────────────────┬──────────────────────────┘
                                        │ DataFrame limpio
                                        ▼
                    ┌──────────────────────────────────────────────┐
                    │                   LOAD                       │
                    │  load.py (SQLAlchemy)                        │
                    │  • Lee MAX(transaction_time) → cursor        │
                    │  • UPSERT por order_id (idempotente)         │
                    │  • SQLite (demo) o PostgreSQL (prod)         │
                    └───────────────────┬──────────────────────────┘
                                        ▼
                              Tabla SQL: binance_payments
                              (lista para BI / análisis)
```

## Decisiones de diseño

- **Carga incremental.** En cada corrida se consulta el `transaction_time` más
  reciente ya almacenado y solo se trae lo posterior. Reejecutar es seguro: el
  `UPSERT` por `order_id` evita duplicados.

- **Idempotencia.** La clave de negocio es `order_id` (no un autoincremental),
  por lo que un mismo registro siempre cae en la misma fila.

- **Privacidad por diseño.** Los datos personales del pagador (nombre, email,
  cuenta) se seudonimizan con un hash truncado antes de persistirse; nunca se
  guardan en claro.

- **Portabilidad del destino.** Al usar SQLAlchemy, el mismo código de carga
  corre contra SQLite (cero configuración, para probar) y PostgreSQL (producción).

## Origen

Adaptado de un pipeline ETL que operé en producción para un exchange de cripto.
La versión original cargaba a **Azure Table Storage** (NoSQL) y gestionaba los
secretos con **Azure Key Vault**. Esta versión de portafolio usa SQL como
destino para destacar el modelado relacional, y datos sintéticos para que sea
ejecutable sin credenciales.
