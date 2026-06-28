"""
Configuración centralizada del pipeline.

Todos los parámetros sensibles (llaves de API, cadena de conexión a la base de
datos) se leen de variables de entorno; nunca se hardcodean. Copia `.env.example`
a `.env` y completa tus valores para correr contra Binance real.
"""
import os

from dotenv import load_dotenv

load_dotenv()

# --- Credenciales de Binance (solo necesarias en modo --source binance) ---
BINANCE_API_KEY = os.getenv("BINANCE_API_KEY", "")
BINANCE_API_SECRET = os.getenv("BINANCE_API_SECRET", "")

# --- Destino de carga ---
# Por defecto SQLite local (cero configuración, ideal para probar el repo).
# Para PostgreSQL: DATABASE_URL=postgresql+psycopg2://user:pass@host:5432/dbname
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///data/payments.db")

# --- Parámetros del pipeline ---
# Meses de histórico a recuperar en una carga completa (--full).
HISTORY_MONTHS = int(os.getenv("HISTORY_MONTHS", "18"))

# Tamaño de página al consultar la API de Binance.
PAGE_LIMIT = int(os.getenv("PAGE_LIMIT", "100"))

# Endpoint de Binance Pay.
BINANCE_BASE_URL = os.getenv("BINANCE_BASE_URL", "https://api.binance.com")
BINANCE_PAY_PATH = "/sapi/v1/pay/transactions"

# Nombre de la tabla destino.
TABLE_NAME = os.getenv("TABLE_NAME", "binance_payments")
