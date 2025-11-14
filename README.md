# E-commerce Data Ingestion Exercise

Deterministic Python 3.11+ pipeline that generates synthetic e-commerce CSVs, ingests them into SQLite, runs analytical queries, and validates the whole flow with pytest and CI.

## Setup

```bash
python -m venv .venv
source .venv/bin/activate  # On Windows use: .venv\Scripts\activate
pip install -r requirements.txt
```

## Data Pipeline

```bash
python scripts/generate_data.py --rows 500
python scripts/ingest_sqlite.py --db data/ecommerce.sqlite3
python scripts/queries.py
```

## Testing

```bash
pytest
```

## Git Workflow

```bash
git status
git add .
git commit -m "Add ecommerce ingestion pipeline"
git push origin main
```

## Notes

- All CSVs and the SQLite database live under `data/`.
- DO NOT commit `data/ecommerce.sqlite3` or any generated CSVs to git.
