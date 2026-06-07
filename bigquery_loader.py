"""
BigQuery Loader Script
Loads transformed telecom KPI data into BigQuery curated dataset.
"""

from google.cloud import bigquery
import pandas as pd
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
PROJECT_ID = "your-gcp-project-id"        # Replace with your GCP project ID
DATASET_ID = "telecom_kpi"
TABLE_ID = "curated_kpi"
FULL_TABLE_ID = f"{PROJECT_ID}.{DATASET_ID}.{TABLE_ID}"

# ---------------------------------------------------------------------------
# Schema Definition
# ---------------------------------------------------------------------------
SCHEMA = [
    bigquery.SchemaField("customer_id",      "STRING",    mode="REQUIRED"),
    bigquery.SchemaField("billing_amount",   "FLOAT64",   mode="NULLABLE"),
    bigquery.SchemaField("churn_flag",       "BOOLEAN",   mode="NULLABLE"),
    bigquery.SchemaField("network_uptime",   "FLOAT64",   mode="NULLABLE"),
    bigquery.SchemaField("service_type",     "STRING",    mode="NULLABLE"),
    bigquery.SchemaField("region",           "STRING",    mode="NULLABLE"),
    bigquery.SchemaField("report_date",      "DATE",      mode="REQUIRED"),
    bigquery.SchemaField("ingestion_ts",     "TIMESTAMP", mode="NULLABLE"),
]


def create_dataset_if_not_exists(client: bigquery.Client) -> None:
    """Create BigQuery dataset if it does not already exist."""
    dataset_ref = bigquery.Dataset(f"{PROJECT_ID}.{DATASET_ID}")
    dataset_ref.location = "US"
    try:
        client.get_dataset(dataset_ref)
        logger.info(f"Dataset {DATASET_ID} already exists.")
    except Exception:
        client.create_dataset(dataset_ref, exists_ok=True)
        logger.info(f"Dataset {DATASET_ID} created.")


def create_table_if_not_exists(client: bigquery.Client) -> None:
    """Create BigQuery table with defined schema if it does not exist."""
    table_ref = bigquery.Table(FULL_TABLE_ID, schema=SCHEMA)
    try:
        client.get_table(table_ref)
        logger.info(f"Table {TABLE_ID} already exists.")
    except Exception:
        client.create_table(table_ref, exists_ok=True)
        logger.info(f"Table {TABLE_ID} created.")


def load_dataframe_to_bigquery(df: pd.DataFrame) -> None:
    """
    Load a Pandas DataFrame into the BigQuery curated KPI table.

    Args:
        df: Transformed and validated telecom KPI DataFrame.
    """
    client = bigquery.Client(project=PROJECT_ID)

    create_dataset_if_not_exists(client)
    create_table_if_not_exists(client)

    job_config = bigquery.LoadJobConfig(
        schema=SCHEMA,
        write_disposition=bigquery.WriteDisposition.WRITE_APPEND,
        source_format=bigquery.SourceFormat.PARQUET,
    )

    logger.info(f"Loading {len(df)} records into {FULL_TABLE_ID}...")
    job = client.load_table_from_dataframe(df, FULL_TABLE_ID, job_config=job_config)
    job.result()  # Wait for job to complete

    logger.info(f"Successfully loaded {job.output_rows} rows into {FULL_TABLE_ID}.")


def query_kpi_summary() -> pd.DataFrame:
    """
    Run a sample KPI summary query from BigQuery curated table.

    Returns:
        DataFrame with aggregated KPI metrics by region.
    """
    client = bigquery.Client(project=PROJECT_ID)

    query = f"""
        SELECT
            region,
            service_type,
            COUNT(customer_id)          AS total_customers,
            ROUND(AVG(billing_amount), 2) AS avg_billing,
            ROUND(AVG(network_uptime), 4) AS avg_uptime,
            SUM(CASE WHEN churn_flag THEN 1 ELSE 0 END) AS churned_customers,
            report_date
        FROM `{FULL_TABLE_ID}`
        WHERE report_date >= DATE_SUB(CURRENT_DATE(), INTERVAL 30 DAY)
        GROUP BY region, service_type, report_date
        ORDER BY report_date DESC, churned_customers DESC
    """

    logger.info("Running KPI summary query on BigQuery...")
    df = client.query(query).to_dataframe()
    logger.info(f"Query returned {len(df)} rows.")
    return df


if __name__ == "__main__":
    # Example: query and print KPI summary
    summary = query_kpi_summary()
    print(summary.head(10))
