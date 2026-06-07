"""
Unit Tests - Telecom KPI Pipeline
Tests transformation logic, validation rules, and data quality checks.
Run with: pytest tests/test_pipeline.py -v
"""

import pytest
import pandas as pd
import numpy as np
from datetime import date


# ---------------------------------------------------------------------------
# Helpers — mirrors transformation logic from the pipeline
# ---------------------------------------------------------------------------

def deduplicate(df: pd.DataFrame) -> pd.DataFrame:
    """Remove duplicate records based on customer_id and report_date."""
    return df.drop_duplicates(subset=["customer_id", "report_date"])


def normalize(df: pd.DataFrame) -> pd.DataFrame:
    """Apply business rules: cap negatives, fill nulls, uppercase strings."""
    df = df.copy()
    df["billing_amount"] = df["billing_amount"].clip(lower=0)
    df["churn_flag"] = df["churn_flag"].fillna(False)
    df["network_uptime"] = df["network_uptime"].fillna(0).clip(lower=0, upper=1)
    df["service_type"] = df["service_type"].str.upper().str.strip()
    df["region"] = df["region"].str.upper().str.strip()
    return df


def add_kpi_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Compute derived KPI columns: billing_tier and uptime_category."""
    df = df.copy()

    df["billing_tier"] = pd.cut(
        df["billing_amount"],
        bins=[-1, 199.99, 499.99, float("inf")],
        labels=["Low", "Medium", "High"]
    )

    df["uptime_category"] = pd.cut(
        df["network_uptime"],
        bins=[-0.01, 0.899, 0.949, 0.989, 1.0],
        labels=["Poor", "Fair", "Good", "Excellent"]
    )

    return df


def validate(df: pd.DataFrame) -> list:
    """Run data quality checks. Returns list of issues found."""
    issues = []
    if df["customer_id"].isnull().any():
        issues.append("NULL customer_id values found.")
    if (df["billing_amount"] < 0).any():
        issues.append("Negative billing amounts found.")
    if ((df["network_uptime"] < 0) | (df["network_uptime"] > 1)).any():
        issues.append("Network uptime out of [0, 1] range.")
    duplicates = df.duplicated(subset=["customer_id", "report_date"])
    if duplicates.any():
        issues.append(f"{duplicates.sum()} duplicate customer/date records found.")
    return issues


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def clean_df():
    return pd.DataFrame({
        "customer_id":    ["C001", "C002", "C003"],
        "billing_amount": [150.0,  450.0,  600.0],
        "churn_flag":     [False,  True,   False],
        "network_uptime": [0.98,   0.92,   0.995],
        "service_type":   ["prepaid", "postpaid", "prepaid"],
        "region":         ["south",   "north",    "west"],
        "report_date":    [date(2025, 1, 1)] * 3,
    })


@pytest.fixture
def dirty_df():
    return pd.DataFrame({
        "customer_id":    ["C001", "C001", None,   "C004"],
        "billing_amount": [150.0,  150.0,  -50.0,  800.0],
        "churn_flag":     [False,  False,  None,   True],
        "network_uptime": [0.98,   0.98,   1.5,    0.85],
        "service_type":   [" prepaid ", "prepaid", "POSTPAID", "postpaid"],
        "region":         ["south", "south", "north", "east"],
        "report_date":    [date(2025, 1, 1), date(2025, 1, 1), date(2025, 1, 1), date(2025, 1, 1)],
    })


# ---------------------------------------------------------------------------
# Tests: Deduplication
# ---------------------------------------------------------------------------

class TestDeduplication:

    def test_removes_exact_duplicates(self, dirty_df):
        result = deduplicate(dirty_df)
        # C001 on 2025-01-01 appears twice — should be reduced to one
        c001_rows = result[result["customer_id"] == "C001"]
        assert len(c001_rows) == 1

    def test_clean_data_unchanged(self, clean_df):
        result = deduplicate(clean_df)
        assert len(result) == len(clean_df)


# ---------------------------------------------------------------------------
# Tests: Normalization
# ---------------------------------------------------------------------------

class TestNormalization:

    def test_negative_billing_clipped_to_zero(self, dirty_df):
        result = normalize(dirty_df)
        assert (result["billing_amount"] >= 0).all()

    def test_null_churn_flag_filled_false(self, dirty_df):
        result = normalize(dirty_df)
        assert result["churn_flag"].isnull().sum() == 0

    def test_uptime_capped_at_1(self, dirty_df):
        result = normalize(dirty_df)
        assert (result["network_uptime"] <= 1).all()

    def test_service_type_uppercased(self, dirty_df):
        result = normalize(dirty_df)
        assert result["service_type"].str.isupper().all()

    def test_region_uppercased(self, dirty_df):
        result = normalize(dirty_df)
        assert result["region"].str.isupper().all()

    def test_service_type_stripped(self, dirty_df):
        result = normalize(dirty_df)
        assert not result["service_type"].str.startswith(" ").any()


# ---------------------------------------------------------------------------
# Tests: KPI Column Generation
# ---------------------------------------------------------------------------

class TestKPIColumns:

    def test_billing_tier_low(self, clean_df):
        result = add_kpi_columns(clean_df)
        assert result.loc[result["billing_amount"] == 150.0, "billing_tier"].values[0] == "Low"

    def test_billing_tier_medium(self, clean_df):
        result = add_kpi_columns(clean_df)
        assert result.loc[result["billing_amount"] == 450.0, "billing_tier"].values[0] == "Medium"

    def test_billing_tier_high(self, clean_df):
        result = add_kpi_columns(clean_df)
        assert result.loc[result["billing_amount"] == 600.0, "billing_tier"].values[0] == "High"

    def test_uptime_excellent(self, clean_df):
        result = add_kpi_columns(clean_df)
        assert result.loc[result["network_uptime"] == 0.995, "uptime_category"].values[0] == "Excellent"

    def test_uptime_fair(self, clean_df):
        result = add_kpi_columns(clean_df)
        assert result.loc[result["network_uptime"] == 0.92, "uptime_category"].values[0] == "Fair"

    def test_no_null_kpi_columns(self, clean_df):
        result = add_kpi_columns(clean_df)
        assert result["billing_tier"].isnull().sum() == 0
        assert result["uptime_category"].isnull().sum() == 0


# ---------------------------------------------------------------------------
# Tests: Data Validation
# ---------------------------------------------------------------------------

class TestValidation:

    def test_clean_data_passes_validation(self, clean_df):
        issues = validate(clean_df)
        assert issues == [], f"Unexpected issues: {issues}"

    def test_null_customer_id_caught(self):
        df = pd.DataFrame({
            "customer_id": [None], "billing_amount": [100.0],
            "network_uptime": [0.95], "report_date": [date(2025, 1, 1)]
        })
        issues = validate(df)
        assert any("NULL customer_id" in i for i in issues)

    def test_negative_billing_caught(self):
        df = pd.DataFrame({
            "customer_id": ["C001"], "billing_amount": [-10.0],
            "network_uptime": [0.95], "report_date": [date(2025, 1, 1)]
        })
        issues = validate(df)
        assert any("Negative billing" in i for i in issues)

    def test_uptime_out_of_range_caught(self):
        df = pd.DataFrame({
            "customer_id": ["C001"], "billing_amount": [100.0],
            "network_uptime": [1.5], "report_date": [date(2025, 1, 1)]
        })
        issues = validate(df)
        assert any("uptime" in i for i in issues)

    def test_duplicate_records_caught(self, dirty_df):
        issues = validate(dirty_df)
        assert any("duplicate" in i.lower() for i in issues)
