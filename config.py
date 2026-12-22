
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

DATA_DIR = Path(os.getenv("DATA_DIR", BASE_DIR))

OPENING_FILE = DATA_DIR / "opening_stock.csv"
TRANSACTION_FILE = DATA_DIR / "transactions.csv"
PHYSICAL_FILE = DATA_DIR / "physical_stock.csv"

OUTPUT_DIR = Path(
    os.getenv("OUTPUT_DIR", BASE_DIR / "output")
)

REPORT_FILE = OUTPUT_DIR / "inventory_mismatch_report.txt"

LOG_FILE = Path(
    os.getenv("LOG_FILE", OUTPUT_DIR / "application.log")
)

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
LOG_FILE.parent.mkdir(parents=True, exist_ok=True)

MIN_UNUSUAL_CONSUMPTION = 10
UNUSUAL_MULTIPLIER = 2
