-- ============================================================
-- 02_kpi_analytics.sql
-- Advanced SQL Business Analytics (CTEs & Window Functions)
-- ============================================================

USE telecom_churn_db;

-- 1. Executive KPI Summary (Customer Churn vs Monthly Revenue Churn)
WITH base AS (
    SELECT
        COUNT(*) AS total_customers,
        SUM(CASE WHEN Customer_Status IN ('Stayed', 'Churned') THEN 1 ELSE 0 END) AS historical_customers,
        SUM(CASE WHEN Customer_Status = 'Stayed' THEN 1 ELSE 0 END) AS stayed_customers,
        SUM(CASE WHEN Customer_Status = 'Churned' THEN 1 ELSE 0 END) AS churned_customers,
        SUM(CASE WHEN Customer_Status = 'Joined' THEN 1 ELSE 0 END) AS new_joiners,
        ROUND(SUM(CASE WHEN Customer_Status = 'Churned' THEN Clean_Monthly_Charge ELSE 0 END), 2) AS lost_mrr,
        ROUND(SUM(CASE WHEN Customer_Status = 'Stayed' THEN Clean_Monthly_Charge ELSE 0 END), 2) AS retained_mrr,
        ROUND(SUM(CASE WHEN Customer_Status = 'Joined' THEN Clean_Monthly_Charge ELSE 0 END), 2) AS new_joiner_mrr
    FROM telecom_churn_clean
)
SELECT
    total_customers,
    historical_customers,
    stayed_customers,
    churned_customers,
    new_joiners,
    ROUND(100.0 * churned_customers / total_customers, 2) AS overall_churn_pct,
    ROUND(100.0 * churned_customers / historical_customers, 2) AS historical_churn_pct,
    lost_mrr,
    retained_mrr,
    new_joiner_mrr,
    ROUND(100.0 * lost_mrr / (lost_mrr + retained_mrr), 2) AS mrr_churn_pct
FROM base;

-- 2. Contract x Internet Type Risk Matrix (Window Function: Share of Total Churn)
WITH seg AS (
    SELECT
        Contract,
        Internet_Type,
        COUNT(*) AS customers,
        SUM(Is_Churned) AS churned,
        ROUND(100.0 * SUM(Is_Churned) / COUNT(*), 2) AS churn_rate_pct,
        ROUND(SUM(CASE WHEN Is_Churned = 1 THEN Clean_Monthly_Charge ELSE 0 END), 2) AS lost_mrr
    FROM vw_churn_history
    GROUP BY Contract, Internet_Type
)
SELECT
    Contract,
    Internet_Type,
    customers,
    churned,
    churn_rate_pct,
    ROUND(100.0 * churned / SUM(churned) OVER (), 2) AS share_of_all_churn_pct,
    lost_mrr
FROM seg
ORDER BY churned DESC;

-- 3. State-Level Churn & Revenue Loss Rankings (DENSE_RANK Window Functions)
WITH state_stats AS (
    SELECT
        State,
        COUNT(*) AS historical_customers,
        SUM(Is_Churned) AS churned,
        ROUND(100.0 * SUM(Is_Churned) / COUNT(*), 2) AS churn_rate_pct,
        ROUND(SUM(CASE WHEN Is_Churned = 1 THEN Clean_Monthly_Charge ELSE 0 END), 2) AS lost_mrr
    FROM vw_churn_history
    GROUP BY State
    HAVING COUNT(*) >= 100
)
SELECT
    DENSE_RANK() OVER (ORDER BY churn_rate_pct DESC) AS churn_rate_rank,
    DENSE_RANK() OVER (ORDER BY lost_mrr DESC) AS lost_mrr_rank,
    State,
    historical_customers,
    churned,
    churn_rate_pct,
    lost_mrr
FROM state_stats
ORDER BY churn_rate_rank
LIMIT 10;

-- 4. Monthly Billing Quartiles vs Churn Rate (NTILE(4) Window Function)
WITH billed AS (
    SELECT
        Customer_ID,
        Clean_Monthly_Charge,
        Is_Churned,
        NTILE(4) OVER (ORDER BY Clean_Monthly_Charge) AS charge_quartile
    FROM vw_churn_history
    WHERE Clean_Monthly_Charge IS NOT NULL
)
SELECT
    charge_quartile,
    CASE charge_quartile
        WHEN 1 THEN 'Q1 (Lowest Bill)'
        WHEN 2 THEN 'Q2 (Mid-Low Bill)'
        WHEN 3 THEN 'Q3 (Mid-High Bill)'
        WHEN 4 THEN 'Q4 (Highest Bill)'
    END AS billing_tier,
    COUNT(*) AS customers,
    ROUND(MIN(Clean_Monthly_Charge), 2) AS min_charge,
    ROUND(MAX(Clean_Monthly_Charge), 2) AS max_charge,
    SUM(Is_Churned) AS churned,
    ROUND(100.0 * SUM(Is_Churned) / COUNT(*), 2) AS churn_rate_pct
FROM billed
GROUP BY charge_quartile
ORDER BY charge_quartile;

-- 5. Churn Categories Pareto Analysis (Cumulative Running Total %)
WITH cat_stats AS (
    SELECT
        Churn_Category,
        COUNT(*) AS churned_customers,
        ROUND(SUM(Clean_Monthly_Charge), 2) AS lost_mrr
    FROM vw_churn_history
    WHERE Customer_Status = 'Churned'
    GROUP BY Churn_Category
)
SELECT
    Churn_Category,
    churned_customers,
    ROUND(100.0 * churned_customers / SUM(churned_customers) OVER (), 2) AS pct_of_churn,
    ROUND(
        100.0 * SUM(churned_customers) OVER (
            ORDER BY churned_customers DESC
            ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
        ) / SUM(churned_customers) OVER (),
        2
    ) AS cumulative_pct,
    lost_mrr
FROM cat_stats
ORDER BY churned_customers DESC;

-- 6. Protection Add-ons Retention Impact (Internet Customers Only)
WITH addon_impact AS (
    SELECT 'Online Security' AS addon, Online_Security AS has_addon, Is_Churned
    FROM vw_churn_history WHERE Internet_Service = 'Yes'
    UNION ALL
    SELECT 'Premium Support', Premium_Support, Is_Churned
    FROM vw_churn_history WHERE Internet_Service = 'Yes'
    UNION ALL
    SELECT 'Online Backup', Online_Backup, Is_Churned
    FROM vw_churn_history WHERE Internet_Service = 'Yes'
    UNION ALL
    SELECT 'Device Protection', Device_Protection_Plan, Is_Churned
    FROM vw_churn_history WHERE Internet_Service = 'Yes'
)
SELECT
    addon,
    has_addon,
    COUNT(*) AS customers,
    SUM(Is_Churned) AS churned,
    ROUND(100.0 * SUM(Is_Churned) / COUNT(*), 2) AS churn_rate_pct
FROM addon_impact
GROUP BY addon, has_addon
ORDER BY addon, has_addon;