# Telecom Customer Churn & Retention Analytics

End-to-end customer churn analytics, statistical hypothesis testing, leak-free ML risk scoring, and an Excel retention tracker built on **6,418 Indian telecom customers** across **22 states** (`MySQL 8.0`, `Python`, `SciPy`, `Scikit-learn`, `Excel`).

## Business Problem
Historical customer churn stands at **28.83%** (1,732 of 6,007 past customers), representing **32.37% of historical monthly recurring revenue (MRR)** (`126,752.10` lost vs. `264,793.10` retained). The goal is to prove what drives churn, identify high-risk revenue hotspots, and score **411 newly joined customers** (`17,568.90` MRR) into actionable retention tiers.

## Data Quality Findings Caught & Fixed
1. **Survival bias in naive models:** Cumulative spend columns (`Total_Charges`, `Total_Revenue`) grow with customer lifetime—training on them falsely flags **92.7%** of new joiners as churners. Excluding cumulative features yields properly calibrated risk probabilities.
2. **Negative billing anomalies:** Identified and flagged **107 rows** with negative `Monthly_Charge` (`-10.00` to `-1.00`), excluded them from MRR calculations, and median-imputed them inside the ML pipeline.
3. **Structural NULLs & target leakage:** Imputed 1,390 structural NULLs in `Internet_Type` (`No Internet`) and 3,548 in `Value_Deal` (`No Deal`); kept post-churn fields (`Churn_Category`, `Churn_Reason`) strictly for root-cause Pareto analysis.
4. **Corrupted `Tenure_in_Months` check:** Verified `Tenure_in_Months` is uniformly distributed (1–36) across all statuses (r = 0.0073 with churn) vs. implied active months (`Total_Charges / Monthly_Charge`), so it was excluded from modeling.

## Architecture & Workflow
```text
Raw Excel (2 sheets)
   └── python/prepare_master_data.py ──▶ data/raw/telecom_churn_master.csv (6,418 rows)
          ├── sql/01_cleaning_views.sql ──▶ telecom_churn_clean + vw_churn_history / vw_new_joiners
          ├── sql/02_kpi_analytics.sql  ──▶ CTEs, DENSE_RANK, NTILE(4), Pareto cumulative %
          ├── python/churn_analysis_ml.py ──▶ SciPy tests, 3-model CV comparison, 4 PNG charts, scored CSV
          └── python/build_excel_tracker.py ──▶ excel/Retention_Action_Tracker.xlsx (4 formula-linked tabs)
```

## Key Analytical & Statistical Findings
* **Contract × Internet Hotspot:** **Month-to-Month + Fiber Optic** churns at **62.09%**, driving **58.72%** of all customer churn (`1,017` customers; `86,631.05` lost MRR). Contract type is highly significant (Chi-Square = 1561.13, p < 0.001).
* **Retention Levers (Internet Users):** **Online Security** cuts churn 3x (**45.19% → 14.94%**, Chi-Square = 455.10, p < 0.001); **Premium Support** cuts churn nearly 3x (**45.00% → 15.77%**, Chi-Square = 427.75, p < 0.001).
* **Billing Sensitivity:** Churned customers pay a significantly higher median monthly bill (**79.60** vs. **66.70**, Mann-Whitney U, p = 4.36e-34). Churn climbs from **14.01%** in Q1 bills (`<= 40.65`) to **39.09%** in Q3 (`73.05–90.60`).
* **Geographic & Root-Cause Pareto:** **Jammu & Kashmir** ranks #1 in both churn rate (**58.47%**) and lost MRR (`13,335.55`). Three categories—**Competitor (43.94%)**, **Attitude (17.38%)**, and **Dissatisfaction (17.32%)**—explain **78.64%** of all exits.

![Churn Heatmap](visuals/01_churn_heatmap_contract_internet.png)
![Add-On Impact](visuals/02_addon_retention_impact.png)

## Leak-Free ML Model Comparison (5-Fold CV + 20% Stratified Holdout)
| Model | 5-Fold CV ROC-AUC | Test Accuracy | Test Precision | Test Recall | Test F1 | Test ROC-AUC |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| Logistic Regression (Balanced) | 0.8800 | 77.54% | 57.78% | **82.42%** | 0.6793 | 0.8717 |
| Random Forest (Balanced) | 0.8811 | 79.12% | 60.43% | 80.12% | 0.6890 | 0.8748 |
| **Gradient Boosting (Selected)** | **0.8838** | **83.28%** | **74.33%** | 64.27% | **0.6893** | **0.8823** |

![ROC Curve Comparison](visuals/03_model_roc_comparison.png)
![Feature Importances](visuals/04_top_feature_importances.png)

## New Joiner Retention Pipeline (411 Scored Customers)
| Risk Tier | Customers | % of Joiners | MRR at Risk | Recommended Action |
| :--- | :---: | :---: | :---: | :--- |
| **High Risk (>=70%)** | 59 | 14.4% | 3,256.35 | Priority retention call: 1-Year contract discount + free Security/Support bundle |
| **Medium Risk (40–70%)** | 154 | 37.5% | 7,313.65 | Automated 30-day check-in + Security/Support trial offer |
| **Low Risk (<40%)** | 198 | 48.2% | 6,998.90 | Standard onboarding |

## How to Run
```bash
pip install -r requirements.txt
python python/prepare_master_data.py
# Run sql/01_cleaning_views.sql and sql/02_kpi_analytics.sql in MySQL 8.0
python python/churn_analysis_ml.py
python python/build_excel_tracker.py
```