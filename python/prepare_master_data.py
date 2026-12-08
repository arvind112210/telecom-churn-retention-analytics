import pandas as pd

# 1. Read both populated sheets from the raw Excel file
raw_excel = "data/raw/Prediction_Data.xlsx"
hist_df = pd.read_excel(raw_excel, sheet_name="db_churn vw_churndata")
join_df = pd.read_excel(raw_excel, sheet_name="db_churn vw_joindata")

# 2. Stack them into one master table (no values modified yet)
master_df = pd.concat([hist_df, join_df], ignore_index=True)

# 3. Save as a clean CSV for MySQL and Python
output_csv = "data/raw/telecom_churn_master.csv"
master_df.to_csv(output_csv, index=False)

# 4. Quick sanity check
print("Saved:", output_csv)
print("Total rows:", len(master_df), "| Columns:", master_df.shape[1])
print("Unique customers:", master_df["Customer_ID"].nunique())
print("\nCustomer Status Breakdown:")
print(master_df["Customer_Status"].value_counts())