"""
Telecom KPI Pipeline DAG
Orchestrates end-to-end ingestion, transformation, validation,
and loading of telecom KPI data into BigQuery.
"""

from airflow import DAG
from airflow.operators.python import PythonOperator
from airflow.operators.bash import BashOperator
from airflow.utils.dates import days_ago
from datetime import timedelta
import logging

# ---------------------------------------------------------------------------
# Default Arguments
# ---------------------------------------------------------------------------
default_args = {
    "owner": "yashwanth",
    "depends_on_past": False,
    "email_on_failure": False,
    "email_on_retry": False,
    "retries": 2,
    "retry_delay": timedelta(minutes=5),
}

# ---------------------------------------------------------------------------
# DAG Definition
# ---------------------------------------------------------------------------
with DAG(
    dag_id="telecom_kpi_pipeline",
    default_args=default_args,
    description="End-to-end telecom KPI pipeline: ingest → transform → validate → load to BigQuery",
    schedule_interval="0 6 * * *",  # Runs daily at 6 AM
    start_date=days_ago(1),
    catchup=False,
    tags=["telecom", "etl", "bigquery"],
) as dag:

    # -----------------------------------------------------------------------
    # Task 1: Ingest raw telecom data
    # -----------------------------------------------------------------------
    def ingest_raw_data(**kwargs):
        logging.info("Starting raw data ingestion from telecom source...")
        # Simulate ingestion logic (replace with actual source connection)
        records_ingested = 15000
        logging.info(f"Ingested {records_ingested} records successfully.")
        return records_ingested

    ingest_task = PythonOperator(
        task_id="ingest_raw_data",
        python_callable=ingest_raw_data,
        provide_context=True,
    )

    # -----------------------------------------------------------------------
    # Task 2: Transform and clean data
    # -----------------------------------------------------------------------
    def transform_data(**kwargs):
        logging.info("Running SQL transformation logic on raw telecom data...")
        # Simulate transformation: dedup, normalize, compute KPIs
        transformed_records = 14850
        logging.info(f"Transformation complete. {transformed_records} records ready for validation.")
        return transformed_records

    transform_task = PythonOperator(
        task_id="transform_data",
        python_callable=transform_data,
        provide_context=True,
    )

    # -----------------------------------------------------------------------
    # Task 3: Validate data quality
    # -----------------------------------------------------------------------
    def validate_data(**kwargs):
        logging.info("Running data validation checks...")
        issues = []

        # Simulated validation rules
        null_check_passed = True
        duplicate_check_passed = True
        range_check_passed = True

        if not null_check_passed:
            issues.append("NULL values detected in critical columns.")
        if not duplicate_check_passed:
            issues.append("Duplicate records found.")
        if not range_check_passed:
            issues.append("KPI values out of expected range.")

        if issues:
            raise ValueError(f"Data validation failed: {issues}")

        logging.info("All validation checks passed.")

    validate_task = PythonOperator(
        task_id="validate_data",
        python_callable=validate_data,
        provide_context=True,
    )

    # -----------------------------------------------------------------------
    # Task 4: Load to BigQuery
    # -----------------------------------------------------------------------
    def load_to_bigquery(**kwargs):
        logging.info("Loading validated data into BigQuery...")
        # Replace with actual BigQuery load logic (see scripts/bigquery_loader.py)
        logging.info("Data successfully loaded into BigQuery table: telecom_kpi.curated_kpi")

    load_task = PythonOperator(
        task_id="load_to_bigquery",
        python_callable=load_to_bigquery,
        provide_context=True,
    )

    # -----------------------------------------------------------------------
    # Task 5: Post-load alert
    # -----------------------------------------------------------------------
    alert_task = BashOperator(
        task_id="pipeline_success_alert",
        bash_command='echo "Telecom KPI pipeline completed successfully at $(date)"',
    )

    # -----------------------------------------------------------------------
    # Task Dependencies
    # -----------------------------------------------------------------------
    ingest_task >> transform_task >> validate_task >> load_task >> alert_task
