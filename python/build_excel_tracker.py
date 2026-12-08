import pandas as pd
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

# Load processed datasets generated in Step 3
clean_df = pd.read_csv("data/processed/telecom_churn_clean.csv")
scored_df = pd.read_csv("data/processed/new_joiners_risk_scored.csv")
hyp_df = pd.read_csv("data/processed/hypothesis_test_results.csv")
model_df = pd.read_csv("data/processed/model_comparison.csv")

hist_df = clean_df[clean_df["Customer_Status"].isin(["Stayed", "Churned"])].copy()

wb = openpyxl.Workbook()

# Color & Font Palette
NAVY_FILL = PatternFill("solid", fgColor="1F4E78")
SUBHEADER_FILL = PatternFill("solid", fgColor="D9E1F2")
ZEBRA_FILL = PatternFill("solid", fgColor="F7F9FC")
HIGH_FILL = PatternFill("solid", fgColor="FCE4D6")
MED_FILL = PatternFill("solid", fgColor="FFF2CC")
LOW_FILL = PatternFill("solid", fgColor="E2EFDA")

TITLE_FONT = Font(name="Calibri", size=14, bold=True, color="FFFFFF")
SECTION_FONT = Font(name="Calibri", size=11, bold=True, color="1F4E78")
HEADER_FONT = Font(name="Calibri", size=10, bold=True, color="FFFFFF")
BOLD_FONT = Font(name="Calibri", size=10, bold=True)
BODY_FONT = Font(name="Calibri", size=10)
HIGH_FONT = Font(name="Calibri", size=10, bold=True, color="9C0006")
MED_FONT = Font(name="Calibri", size=10, bold=True, color="9C6500")
LOW_FONT = Font(name="Calibri", size=10, bold=True, color="006100")

THIN_BORDER = Border(
    left=Side(style="thin", color="D9D9D9"),
    right=Side(style="thin", color="D9D9D9"),
    top=Side(style="thin", color="D9D9D9"),
    bottom=Side(style="thin", color="D9D9D9"),
)

def style_header_row(ws, row_idx, max_col):
    for c in range(1, max_col + 1):
        cell = ws.cell(row=row_idx, column=c)
        cell.fill = NAVY_FILL
        cell.font = HEADER_FONT
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = THIN_BORDER
    ws.row_dimensions[row_idx].height = 24

def autofit_columns(ws, min_width=12, max_width=45):
    for col in ws.columns:
        col_letter = get_column_letter(col[0].column)
        max_len = 0
        for cell in col:
            val = str(cell.value) if cell.value is not None else ""
            if val.startswith("="):
                continue
            max_len = max(max_len, len(val))
        ws.column_dimensions[col_letter].width = max(min_width, min(max_len + 3, max_width))

def write_df_block(ws, start_row, title, df_block, number_formats=None):
    number_formats = number_formats or {}
    ws.cell(row=start_row, column=1, value=title).font = SECTION_FONT
    hdr_row = start_row + 1
    for c_idx, col_name in enumerate(df_block.columns, start=1):
        ws.cell(row=hdr_row, column=c_idx, value=col_name)
    style_header_row(ws, hdr_row, len(df_block.columns))

    for r_offset, row_vals in enumerate(df_block.itertuples(index=False), start=1):
        r_idx = hdr_row + r_offset
        for c_idx, val in enumerate(row_vals, start=1):
            cell = ws.cell(row=r_idx, column=c_idx, value=None if pd.isna(val) else val)
            cell.font = BODY_FONT
            cell.border = THIN_BORDER
            if r_offset % 2 == 0:
                cell.fill = ZEBRA_FILL
            col_name = df_block.columns[c_idx - 1]
            if col_name in number_formats:
                cell.number_format = number_formats[col_name]
    return hdr_row + len(df_block) + 2

# ============================================================
# Sheet 1: Executive Summary (Live Excel Formulas -> Sheet 2)
# ============================================================
ws1 = wb.active
ws1.title = "Executive_Summary"
ws1.merge_cells("A1:F1")
ws1["A1"] = "TELECOM CUSTOMER CHURN & RETENTION ACTION TRACKER"
ws1["A1"].font = TITLE_FONT
ws1["A1"].fill = NAVY_FILL
ws1["A1"].alignment = Alignment(horizontal="center", vertical="center")
ws1.row_dimensions[1].height = 30

hist_kpis = pd.DataFrame([
    ["Total Customers Analyzed", len(clean_df), "Stayed + Churned + Joined (6,418 unique IDs)"],
    ["Historical Customers (Stayed + Churned)", len(hist_df), "Used for SQL analytics, hypothesis tests & ML"],
    ["Historical Churned Customers", int(hist_df["Is_Churned"].sum()), "28.83% historical churn rate (26.99% overall)"],
    ["Historical Lost Monthly Revenue (MRR)", round(hist_df.loc[hist_df["Is_Churned"] == 1, "Clean_Monthly_Charge"].sum(), 2), "32.37% of historical MRR (higher-bill customers leave faster)"],
    ["Historical Retained Monthly Revenue (MRR)", round(hist_df.loc[hist_df["Is_Churned"] == 0, "Clean_Monthly_Charge"].sum(), 2), "Active monthly recurring revenue base"],
    ["Flagged Negative Bill Anomalies", int(clean_df["Is_Negative_Charge"].sum()), "Excluded from MRR KPIs; median-imputed in ML pipeline"],
], columns=["Metric", "Value", "Business Note"])

next_row = write_df_block(ws1, 3, "1. Historical Churn & Revenue KPIs (SQL + Python Verified)", hist_kpis)
for r_num, fmt in [(5, "#,##0"), (6, "#,##0"), (7, "#,##0"), (8, "#,##0.00"), (9, "#,##0.00"), (10, "#,##0")]:
    ws1[f"B{r_num}"].number_format = fmt

# Dynamic Formula Table linked to Priority_Call_List
ws1.cell(row=next_row, column=1, value="2. New Joiners Retention Pipeline (Live Excel Formulas Linked to Priority_Call_List)").font = SECTION_FONT
hdr_r = next_row + 1
tier_headers = ["Risk_Tier", "Joiner_Count", "%_of_Joiners", "MRR_at_Risk", "Avg_Risk_Pct", "Target_Action"]
for c_idx, h in enumerate(tier_headers, start=1):
    ws1.cell(row=hdr_r, column=c_idx, value=h)
style_header_row(ws1, hdr_r, len(tier_headers))

last_j_row = len(scored_df) + 1
tiers_meta = [
    ("High Risk (>=70%)", "Immediate retention call: 1-Year discount + free Security/Support"),
    ("Medium Risk (40-70%)", "Automated 30-day check-in + Security/Support trial offer"),
    ("Low Risk (<40%)", "Standard onboarding journey"),
]

for idx, (tier_name, action_txt) in enumerate(tiers_meta, start=1):
    r = hdr_r + idx
    ws1.cell(row=r, column=1, value=tier_name).font = BOLD_FONT
    ws1.cell(row=r, column=2, value=f'=COUNTIF(Priority_Call_List!$K$2:$K${last_j_row}, A{r})').number_format = "#,##0"
    ws1.cell(row=r, column=3, value=f'=B{r}/$B${hdr_r + 4}').number_format = "0.0%"
    ws1.cell(row=r, column=4, value=f'=SUMIF(Priority_Call_List!$K$2:$K${last_j_row}, A{r}, Priority_Call_List!$I$2:$I${last_j_row})').number_format = "#,##0.00"
    ws1.cell(row=r, column=5, value=f'=AVERAGEIF(Priority_Call_List!$K$2:$K${last_j_row}, A{r}, Priority_Call_List!$J$2:$J${last_j_row})/100').number_format = "0.0%"
    ws1.cell(row=r, column=6, value=action_txt)
    fill_use = HIGH_FILL if idx == 1 else (MED_FILL if idx == 2 else LOW_FILL)
    for c in range(1, 7):
        ws1.cell(row=r, column=c).border = THIN_BORDER
    ws1.cell(row=r, column=1).fill = fill_use

tot_r = hdr_r + 4
ws1.cell(row=tot_r, column=1, value="Total New Joiners")
ws1.cell(row=tot_r, column=2, value=f"=SUM(B{hdr_r+1}:B{hdr_r+3})").number_format = "#,##0"
ws1.cell(row=tot_r, column=3, value=f"=SUM(C{hdr_r+1}:C{hdr_r+3})").number_format = "0.0%"
ws1.cell(row=tot_r, column=4, value=f"=SUM(D{hdr_r+1}:D{hdr_r+3})").number_format = "#,##0.00"
ws1.cell(row=tot_r, column=5, value=f"=AVERAGE(Priority_Call_List!$J$2:$J${last_j_row})/100").number_format = "0.0%"
ws1.cell(row=tot_r, column=6, value="Scored with leak-free Gradient Boosting (CV ROC-AUC 0.884)")
for c in range(1, 7):
    ws1.cell(row=tot_r, column=c).fill = SUBHEADER_FILL
    ws1.cell(row=tot_r, column=c).font = BOLD_FONT
    ws1.cell(row=tot_r, column=c).border = THIN_BORDER

takeaways = pd.DataFrame([
    ["#1 Churn Hotspot", "Month-to-Month + Fiber Optic = 62.1% churn rate, driving 58.7% of all churn (1,017 customers; 86,631.05 lost MRR)."],
    ["#1 Retention Lever", "Online Security cuts internet churn 3x (45.2% -> 14.9%); Premium Support cuts it nearly 3x (45.0% -> 15.8%)."],
    ["#1 High-Risk State", "Jammu & Kashmir ranks #1 in both churn rate (58.5%) and lost MRR (13,335.55) among states with 100+ customers."],
    ["Model Improvement", "Removing cumulative lifetime spend fixed survival bias - reducing false alarms on new joiners from 92.7% to 14.4% High-Risk."],
], columns=["Key Finding", "Actionable Insight"])
write_df_block(ws1, tot_r + 2, "3. Executive Takeaways", takeaways)

# ============================================================
# Sheet 2: Priority Call List (All 411 Scored New Joiners)
# ============================================================
ws2 = wb.create_sheet("Priority_Call_List")
scored_out = scored_df.copy()
scored_out["Outreach_Status"] = "Pending"

for c_idx, col_name in enumerate(scored_out.columns, start=1):
    ws2.cell(row=1, column=c_idx, value=col_name)
style_header_row(ws2, 1, len(scored_out.columns))

for r_idx, row_vals in enumerate(scored_out.itertuples(index=False), start=2):
    tier = row_vals[10]
    for c_idx, val in enumerate(row_vals, start=1):
        cell = ws2.cell(row=r_idx, column=c_idx, value=None if pd.isna(val) else val)
        cell.font = BODY_FONT
        cell.border = THIN_BORDER
        if c_idx == 9:
            cell.number_format = "#,##0.00"
        elif c_idx == 10:
            cell.number_format = "0.0"
        elif c_idx == 11:
            if tier == "High Risk (>=70%)":
                cell.fill, cell.font = HIGH_FILL, HIGH_FONT
            elif tier == "Medium Risk (40-70%)":
                cell.fill, cell.font = MED_FILL, MED_FONT
            else:
                cell.fill, cell.font = LOW_FILL, LOW_FONT

ws2.auto_filter.ref = f"A1:{get_column_letter(len(scored_out.columns))}{len(scored_out) + 1}"
ws2.freeze_panes = "A2"

# ============================================================
# Sheet 3: Segment Analysis
# ============================================================
ws3 = wb.create_sheet("Segment_Analysis")

seg_ci = hist_df.groupby(["Contract", "Internet_Type"], as_index=False).agg(
    Customers=("Customer_ID", "count"),
    Churned=("Is_Churned", "sum"),
    Lost_MRR=("Clean_Monthly_Charge", lambda s: round(s[hist_df.loc[s.index, "Is_Churned"] == 1].sum(), 2))
)
seg_ci["Churn_Rate"] = seg_ci["Churned"] / seg_ci["Customers"]
seg_ci["Share_of_Churn"] = seg_ci["Churned"] / seg_ci["Churned"].sum()
seg_ci = seg_ci[["Contract", "Internet_Type", "Customers", "Churned", "Churn_Rate", "Share_of_Churn", "Lost_MRR"]].sort_values("Churned", ascending=False)

r3 = write_df_block(
    ws3, 1, "1. Contract x Internet Type Risk Matrix", seg_ci,
    {"Customers": "#,##0", "Churned": "#,##0", "Churn_Rate": "0.0%", "Share_of_Churn": "0.0%", "Lost_MRR": "#,##0.00"}
)

st_df = hist_df.groupby("State", as_index=False).agg(
    Customers=("Customer_ID", "count"),
    Churned=("Is_Churned", "sum"),
    Lost_MRR=("Clean_Monthly_Charge", lambda s: round(s[hist_df.loc[s.index, "Is_Churned"] == 1].sum(), 2))
)
st_df = st_df[st_df["Customers"] >= 100].copy()
st_df["Churn_Rate"] = st_df["Churned"] / st_df["Customers"]
st_df = st_df.sort_values("Churn_Rate", ascending=False).head(10)[["State", "Customers", "Churned", "Churn_Rate", "Lost_MRR"]]

r3 = write_df_block(
    ws3, r3, "2. Top 10 States by Churn Rate (States with 100+ Historical Customers)", st_df,
    {"Customers": "#,##0", "Churned": "#,##0", "Churn_Rate": "0.0%", "Lost_MRR": "#,##0.00"}
)

inet = hist_df[hist_df["Internet_Service"] == "Yes"]
addon_rows = []
for col, label in [
    ("Online_Security", "Online Security"),
    ("Premium_Support", "Premium Support"),
    ("Online_Backup", "Online Backup"),
    ("Device_Protection_Plan", "Device Protection"),
]:
    for val in ["No", "Yes"]:
        sub = inet[inet[col] == val]
        addon_rows.append({
            "Add_On": label,
            "Subscribed": val,
            "Customers": len(sub),
            "Churned": int(sub["Is_Churned"].sum()),
            "Churn_Rate": sub["Is_Churned"].mean()
        })
addon_tbl = pd.DataFrame(addon_rows)
write_df_block(
    ws3, r3, "3. Protection Add-On Retention Impact (Internet Users Only)", addon_tbl,
    {"Customers": "#,##0", "Churned": "#,##0", "Churn_Rate": "0.0%"}
)

# ============================================================
# Sheet 4: Stats & ML Validation
# ============================================================
ws4 = wb.create_sheet("Stats_and_ML")
r4 = write_df_block(ws4, 1, "1. Statistical Hypothesis Tests (SciPy)", hyp_df)
write_df_block(
    ws4, r4, "2. Leak-Free ML Model Comparison (5-Fold CV + 20% Holdout Test)", model_df,
    {
        "CV_ROC_AUC": "0.0000", "Test_Accuracy": "0.0%", "Test_Precision": "0.0%",
        "Test_Recall": "0.0%", "Test_F1": "0.0%", "Test_ROC_AUC": "0.0000"
    }
)

for ws in [ws1, ws2, ws3, ws4]:
    autofit_columns(ws)

ws1.column_dimensions["A"].width = 40
ws1.column_dimensions["C"].width = 58
ws1.column_dimensions["F"].width = 58
ws2.column_dimensions["L"].width = 58
ws4.column_dimensions["A"].width = 52

out_path = "excel/Retention_Action_Tracker.xlsx"
wb.save(out_path)
print("Saved:", out_path)