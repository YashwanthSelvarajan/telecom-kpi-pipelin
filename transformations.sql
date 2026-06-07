-- =============================================================================
-- Telecom KPI Pipeline - SQL Transformation Queries
-- Purpose: Clean, normalize, and compute KPIs from raw telecom data
-- Target:  BigQuery (telecom_kpi.curated_kpi)
-- =============================================================================


-- -----------------------------------------------------------------------------
-- Step 1: Deduplicate raw records
-- -----------------------------------------------------------------------------
CREATE OR REPLACE TABLE `telecom_kpi.staging_deduped` AS
SELECT DISTINCT
    customer_id,
    billing_amount,
    churn_flag,
    network_uptime,
    service_type,
    region,
    report_date,
    CURRENT_TIMESTAMP() AS ingestion_ts
FROM `telecom_kpi.raw_telecom`
WHERE customer_id IS NOT NULL
  AND report_date IS NOT NULL;


-- -----------------------------------------------------------------------------
-- Step 2: Normalize and apply business rules
-- -----------------------------------------------------------------------------
CREATE OR REPLACE TABLE `telecom_kpi.staging_normalized` AS
SELECT
    customer_id,

    -- Cap billing amount at 0 (no negative billing)
    GREATEST(billing_amount, 0)                         AS billing_amount,

    -- Default NULL churn flag to FALSE
    COALESCE(churn_flag, FALSE)                         AS churn_flag,

    -- Cap network uptime between 0 and 1
    LEAST(GREATEST(COALESCE(network_uptime, 0), 0), 1) AS network_uptime,

    UPPER(TRIM(service_type))                           AS service_type,
    UPPER(TRIM(region))                                 AS region,
    report_date,
    ingestion_ts

FROM `telecom_kpi.staging_deduped`;


-- -----------------------------------------------------------------------------
-- Step 3: Build curated KPI layer (ADS layer)
-- -----------------------------------------------------------------------------
CREATE OR REPLACE TABLE `telecom_kpi.curated_kpi` AS
SELECT
    customer_id,
    billing_amount,
    churn_flag,
    network_uptime,
    service_type,
    region,
    report_date,
    ingestion_ts,

    -- Derived KPI: billing tier
    CASE
        WHEN billing_amount >= 500 THEN 'High'
        WHEN billing_amount >= 200 THEN 'Medium'
        ELSE 'Low'
    END AS billing_tier,

    -- Derived KPI: uptime category
    CASE
        WHEN network_uptime >= 0.99 THEN 'Excellent'
        WHEN network_uptime >= 0.95 THEN 'Good'
        WHEN network_uptime >= 0.90 THEN 'Fair'
        ELSE 'Poor'
    END AS uptime_category

FROM `telecom_kpi.staging_normalized`;


-- -----------------------------------------------------------------------------
-- Step 4: Data validation checks (run after curated load)
-- -----------------------------------------------------------------------------

-- Check 1: Null customer IDs
SELECT COUNT(*) AS null_customer_ids
FROM `telecom_kpi.curated_kpi`
WHERE customer_id IS NULL;

-- Check 2: Negative billing amounts
SELECT COUNT(*) AS negative_billing
FROM `telecom_kpi.curated_kpi`
WHERE billing_amount < 0;

-- Check 3: Network uptime out of range
SELECT COUNT(*) AS uptime_out_of_range
FROM `telecom_kpi.curated_kpi`
WHERE network_uptime < 0 OR network_uptime > 1;

-- Check 4: Duplicate customer records per report date
SELECT customer_id, report_date, COUNT(*) AS record_count
FROM `telecom_kpi.curated_kpi`
GROUP BY customer_id, report_date
HAVING COUNT(*) > 1;


-- -----------------------------------------------------------------------------
-- Step 5: KPI summary for dashboarding (Power BI / Tableau source query)
-- -----------------------------------------------------------------------------
SELECT
    region,
    service_type,
    billing_tier,
    uptime_category,
    COUNT(customer_id)                                      AS total_customers,
    ROUND(AVG(billing_amount), 2)                           AS avg_billing_amount,
    ROUND(AVG(network_uptime) * 100, 2)                     AS avg_uptime_pct,
    SUM(CASE WHEN churn_flag THEN 1 ELSE 0 END)             AS churned_customers,
    ROUND(
        SUM(CASE WHEN churn_flag THEN 1 ELSE 0 END) * 100.0
        / COUNT(customer_id), 2
    )                                                       AS churn_rate_pct,
    report_date
FROM `telecom_kpi.curated_kpi`
WHERE report_date >= DATE_SUB(CURRENT_DATE(), INTERVAL 30 DAY)
GROUP BY region, service_type, billing_tier, uptime_category, report_date
ORDER BY report_date DESC, churn_rate_pct DESC;
