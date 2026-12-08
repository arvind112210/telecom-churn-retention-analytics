# Telecom Customer Churn & Retention Analytics

End-to-end customer churn analytics, statistical hypothesis testing, leak-free ML risk scoring, and an Excel retention tracker built on **6,418 Indian telecom customers** across **22 states** (`MySQL 8.0`, `Python`, `SciPy`, `Scikit-learn`, `Excel`).

## Business Problem
Historical customer churn stands at **28.83%** (1,732 of 6,007 past customers), representing **32.37% of historical monthly recurring revenue (MRR)** (`126,752.10` lost vs. `264,793.10` retained). The goal is to prove what drives churn, identify high-risk revenue hotspots, and score **411 newly joined customers** (`17,568.90` MRR) into actionable retention tiers.

## Data Quality Findings Caught & Fixed
1. **Survival bias in naive models:** Cumulative spend columns (`Total_Charges`, `Total_Revenue`) grow with customer lifetime—training on them falsely flags **92.7%** of new joiners as churners. Excluding cumulative features yields properly calibrated risk probabilities.
2. **Negative billing anomalies:** Identified and flagged **107 rows** with negative `Monthly_Charge` (`-10.00` to `-1.00`), excluded them from MRR calculations, and median-imputed them inside the ML pipeline.
3. **Structural NULLs & target leakage:** Imputed 1,390 structural NULLs in `Internet_Type` (`No Internet`) and 3,548 in `Value_Deal` (`No Deal`); kept post-churn fields (`Churn_Category`, `Churn_Reason`) strictly for root-cause Pareto analysis.
4. **Corrupted `Tenure_in_Months` check:** Verified `Tenure_in_Months` is uniformly distributed (1–36) across all statuses ($r = 0.0073$ with churn) vs. implied active months (`Total_Charges / Monthly_Charge`), so it was excluded from modeling.

## Architecture & Workflow
```text
Raw Excel (2 sheets)
   └── python/prepare_master_data.py ──▶ data/raw/telecom_churn_master.csv (6,418 rows)
          ├── sql/01_cleaning_views.sql ──▶ telecom_churn_clean + vw_churn_history / vw_new_joiners
          ├── sql/02_kpi_analytics.sql  ──▶ CTEs, DENSE_RANK, NTILE(4), Pareto cumulative %
          ├── python/churn_analysis_ml.py ──▶ SciPy tests, 3-model CV comparison, 4 PNG charts, scored CSV
          └── python/build_excel_tracker.py ──▶ excel/Retention_Action_Tracker.xlsx (4 formula-linked tabs)

:- how to run

pip install -r requirements.txt
python python/prepare_master_data.py
# Run sql/01_cleaning_views.sql and sql/02_kpi_analytics.sql in MySQL 8.0
python python/churn_analysis_ml.py
python python/build_excel_tracker.py