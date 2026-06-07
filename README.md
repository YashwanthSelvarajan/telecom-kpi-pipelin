# Telecom KPI Data Pipeline & Orchestration System

An end-to-end data engineering pipeline that ingests, transforms, validates, and loads telecom KPI data into **BigQuery**, orchestrated with **Apache Airflow**.

---

## Tech Stack

| Layer | Tools |
|---|---|
| Orchestration | Apache Airflow (DAG authoring) |
| Data Warehouse | Google BigQuery |
| Transformation | Python, SQL, Pandas |
| Validation & Testing | pytest, custom validation logic |
| CI/CD | GitHub Actions |
| Visualization | Power BI, Tableau |
| Version Control | Git |

---

## Project Structure

```
telecom-kpi-pipeline/
├── dags/
│   └── telecom_kpi_dag.py        # Airflow DAG: ingest → transform → validate → load
├── scripts/
│   └── bigquery_loader.py        # BigQuery dataset/table creation and data loading
├── sql/
│   └── transformations.sql       # SQL transformation and validation queries (BigQuery)
├── tests/
│   └── test_pipeline.py          # Unit tests for transformation and validation logic
├── .github/
│   └── workflows/
│       └── ci.yml                # GitHub Actions CI: runs tests on every push
├── requirements.txt
└── README.md
```

---

## Pipeline Architecture

```
Raw Telecom Data
      │
      ▼
[Airflow DAG] ──► Ingest Raw Data
                       │
                       ▼
                  Transform & Normalize (SQL + Python)
                       │
                       ▼
                  Validate Data Quality
                  (null checks, range checks, dedup)
                       │
                       ▼
                  Load to BigQuery (curated_kpi table)
                       │
                       ▼
                  Power BI / Tableau Dashboards
```

---

## KPIs Tracked

- **Churn Rate** — % of customers churned per region/service type
- **Billing Accuracy** — Average billing amount by tier
- **Network Uptime** — Uptime % categorized as Excellent / Good / Fair / Poor
- **Service KPIs** — Breakdown by prepaid vs postpaid segments

---

## How to Run

### 1. Install dependencies
```bash
pip install -r requirements.txt
```

### 2. Run unit tests
```bash
pytest tests/test_pipeline.py -v
```

### 3. Run Airflow locally
```bash
airflow db init
airflow webserver --port 8080
airflow scheduler
```
Then navigate to `http://localhost:8080` and trigger `telecom_kpi_pipeline`.

### 4. Configure BigQuery
- Set your GCP project ID in `scripts/bigquery_loader.py`
- Authenticate: `gcloud auth application-default login`

---

## CI/CD

Every push to `main` or `develop` triggers GitHub Actions to:
1. Run all unit tests via `pytest`
2. Lint code via `flake8`

---

## Author

**Yashwanth Selvarajan**
[LinkedIn](https://www.linkedin.com/in/yashwanth-selvarajan) | [GitHub](https://github.com/YashwanthSelvarajan)
