# QSR Inventory Analysis

This is a modular organization of the original QSR inventory analysis program.
The existing inventory calculations, validation rules, anomaly detection,
logging messages, and report layout are retained.

## Files

- `main.py` – application entry point and logging setup
- `inventory.py` – CSV loading, inventory analysis, stock calculations
- `validation.py` – existing input validation helpers and custom exceptions
- `reporting.py` – existing text report generation
- `models.py` – `StockRecord` and `Transaction` data classes
- `config.py` – existing input/output paths and thresholds

## Input files

Keep these CSV files in the same folder as `main.py`:

- `opening_stock.csv`
- `transactions.csv`
- `physical_stock.csv`

## Run

```bash
python main.py
```

The report is generated at `output/inventory_mismatch_report.txt`.
The log is written to `application.log`.
