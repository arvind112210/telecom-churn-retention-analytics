-- ============================================================
-- 01_cleaning_views.sql
-- Staging Setup, Data Quality Audit, Cleaning & Analytical Views
-- ============================================================

CREATE DATABASE IF NOT EXISTS telecom_churn_db;
USE telecom_churn_db;

-- 1. Raw staging table (matches telecom_churn_master.csv)
DROP TABLE IF EXISTS stg_telecom_churn;
CREATE TABLE stg_telecom_churn (
    Customer_ID VARCHAR(20) PRIMARY KEY,
    Gender VARCHAR(10),
    Age INT,
    Married VARCHAR(5),
    State VARCHAR(30),
    Number_of_Referrals INT,
    Tenure_in_Months INT,
    Value_Deal VARCHAR(20),
    Phone_Service VARCHAR(5),
    Multiple_Lines VARCHAR(5),
    Internet_Service VARCHAR(5),
    Internet_Type VARCHAR(20),
    Online_Security VARCHAR(5),
    Online_Backup VARCHAR(5),
    Device_Protection_Plan VARCHAR(5),
    Premium_Support VARCHAR(5),
    Streaming_TV VARCHAR(5),
    Streaming_Movies VARCHAR(5),
    Streaming_Music VARCHAR(5),
    Unlimited_Data VARCHAR(5),
    Contract VARCHAR(20),
    Paperless_Billing VARCHAR(5),
    Payment_Method VARCHAR(25),
    Monthly_Charge DECIMAL(10,2),
    Total_Charges DECIMAL(10,2),
    Total_Refunds DECIMAL(10,2),
    Total_Extra_Data_Charges INT,
    Total_Long_Distance_Charges DECIMAL(10,2),
    Total_Revenue DECIMAL(10,2),
    Customer_Status VARCHAR(15),
    Churn_Category VARCHAR(25),
    Churn_Reason VARCHAR(60)
);

LOAD DATA LOCAL INFILE 'data/raw/telecom_churn_master.csv'
INTO TABLE stg_telecom_churn
FIELDS TERMINATED BY ','
ENCLOSED BY '"'
LINES TERMINATED BY '\r\n'
IGNORE 1 ROWS;

-- 2. Data Quality Audit on Raw Data
SELECT
    COUNT(*) AS total_rows,
    COUNT(DISTINCT Customer_ID) AS unique_customers,
    SUM(CASE WHEN Value_Deal IS NULL OR TRIM(Value_Deal) = '' THEN 1 ELSE 0 END) AS blank_value_deal,
    SUM(CASE WHEN Internet_Type IS NULL OR TRIM(Internet_Type) = '' THEN 1 ELSE 0 END) AS blank_internet_type,
    SUM(CASE WHEN Monthly_Charge < 0 THEN 1 ELSE 0 END) AS negative_monthly_charges
FROM stg_telecom_churn;

-- 3. Build Clean Analytics Table
DROP TABLE IF EXISTS telecom_churn_clean;
CREATE TABLE telecom_churn_clean AS
SELECT
    Customer_ID,
    Gender,
    Age,
    CASE
        WHEN Age < 30 THEN '18-29'
        WHEN Age BETWEEN 30 AND 44 THEN '30-44'
        WHEN Age BETWEEN 45 AND 59 THEN '45-59'
        ELSE '60+'
    END AS Age_Group,
    Married,
    State,
    Number_of_Referrals,
    Tenure_in_Months,
    COALESCE(NULLIF(TRIM(Value_Deal), ''), 'No Deal') AS Value_Deal,
    Phone_Service,
    Multiple_Lines,
    Internet_Service,
    COALESCE(NULLIF(TRIM(Internet_Type), ''), 'No Internet') AS Internet_Type,
    Online_Security,
    Online_Backup,
    Device_Protection_Plan,
    Premium_Support,
    Streaming_TV,
    Streaming_Movies,
    Streaming_Music,
    Unlimited_Data,
    Contract,
    Paperless_Billing,
    Payment_Method,
    Monthly_Charge AS Raw_Monthly_Charge,
    CASE WHEN Monthly_Charge < 0 THEN 1 ELSE 0 END AS Is_Negative_Charge,
    CASE WHEN Monthly_Charge > 0 THEN Monthly_Charge ELSE NULL END AS Clean_Monthly_Charge,
    Total_Charges,
    Total_Refunds,
    Total_Extra_Data_Charges,
    Total_Long_Distance_Charges,
    Total_Revenue,
    CASE
        WHEN Monthly_Charge > 0 THEN ROUND(Total_Charges / Monthly_Charge, 1)
        ELSE NULL
    END AS Implied_Active_Months,
    Customer_Status,
    CASE WHEN Customer_Status = 'Churned' THEN 1 ELSE 0 END AS Is_Churned,
    Churn_Category,
    Churn_Reason
FROM stg_telecom_churn;

-- 4. Create Reusable Views (Separates Historical Data vs New Joiners)
CREATE OR REPLACE VIEW vw_churn_history AS
SELECT *
FROM telecom_churn_clean
WHERE Customer_Status IN ('Stayed', 'Churned');

CREATE OR REPLACE VIEW vw_new_joiners AS
SELECT *
FROM telecom_churn_clean
WHERE Customer_Status = 'Joined';

-- Quick Check: confirm row counts match (4275 Stayed, 1732 Churned, 411 Joined)
SELECT Customer_Status, COUNT(*) AS customers, SUM(Is_Negative_Charge) AS negative_bill_flags
FROM telecom_churn_clean
GROUP BY Customer_Status;