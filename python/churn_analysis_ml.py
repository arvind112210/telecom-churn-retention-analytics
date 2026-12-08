import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from scipy.stats import chi2_contingency, mannwhitneyu
from sklearn.model_selection import train_test_split, StratifiedKFold, cross_validate
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score, f1_score,
    roc_auc_score, roc_curve
)

sns.set_theme(style="whitegrid")

# ============================================================
# 1. Load & Clean Data (mirrors sql/01_cleaning_views.sql)
# ============================================================
df = pd.read_csv("data/raw/telecom_churn_master.csv")

df["Value_Deal"] = df["Value_Deal"].fillna("No Deal").astype(str).str.strip().replace("", "No Deal")
df["Internet_Type"] = df["Internet_Type"].fillna("No Internet").astype(str).str.strip().replace("", "No Internet")
df["Is_Negative_Charge"] = (df["Monthly_Charge"] < 0).astype(int)
df["Clean_Monthly_Charge"] = np.where(df["Monthly_Charge"] > 0, df["Monthly_Charge"], np.nan)
df["Is_Churned"] = (df["Customer_Status"] == "Churned").astype(int)
df["Age_Group"] = pd.cut(df["Age"], bins=[0, 29, 44, 59, 120], labels=["18-29", "30-44", "45-59", "60+"])

df.to_csv("data/processed/telecom_churn_clean.csv", index=False)

hist_df = df[df["Customer_Status"].isin(["Stayed", "Churned"])].copy()
join_df = df[df["Customer_Status"] == "Joined"].copy()

# ============================================================
# 2. Statistical Hypothesis Testing (SciPy)
# ============================================================
hyp_results = []

for label, sub_df, col in [
    ("Contract Type vs Churn", hist_df, "Contract"),
    ("Online Security vs Churn (Internet Users)", hist_df[hist_df["Internet_Service"] == "Yes"], "Online_Security"),
    ("Premium Support vs Churn (Internet Users)", hist_df[hist_df["Internet_Service"] == "Yes"], "Premium_Support"),
    ("Internet Type vs Churn (Internet Users)", hist_df[hist_df["Internet_Service"] == "Yes"], "Internet_Type"),
]:
    ct = pd.crosstab(sub_df[col], sub_df["Is_Churned"])
    chi2, p_val, _, _ = chi2_contingency(ct)
    hyp_results.append({
        "Hypothesis_Test": label,
        "Method": "Chi-Square",
        "Statistic": round(chi2, 2),
        "p_value": f"{p_val:.2e}",
        "Significant_at_0.05": "Yes" if p_val < 0.05 else "No"
    })

for label, col in [
    ("Monthly Charge (Churned vs Stayed)", "Clean_Monthly_Charge"),
    ("Customer Age (Churned vs Stayed)", "Age"),
]:
    g1 = hist_df.loc[hist_df["Is_Churned"] == 1, col].dropna()
    g0 = hist_df.loc[hist_df["Is_Churned"] == 0, col].dropna()
    u_stat, p_val = mannwhitneyu(g1, g0, alternative="two-sided")
    hyp_results.append({
        "Hypothesis_Test": f"{label} [Med: {g1.median():.1f} vs {g0.median():.1f}]",
        "Method": "Mann-Whitney U",
        "Statistic": round(u_stat, 1),
        "p_value": f"{p_val:.2e}",
        "Significant_at_0.05": "Yes" if p_val < 0.05 else "No"
    })

hyp_df = pd.DataFrame(hyp_results)
hyp_df.to_csv("data/processed/hypothesis_test_results.csv", index=False)
print("=== 1. HYPOTHESIS TEST RESULTS ===")
print(hyp_df.to_string(index=False))

# ============================================================
# 3. Leak-Free ML Pipeline (Excludes Cumulative Totals & Leakage)
# ============================================================
num_features = ["Age", "Number_of_Referrals", "Clean_Monthly_Charge"]
cat_features = [
    "Gender", "Married", "State", "Value_Deal",
    "Phone_Service", "Multiple_Lines", "Internet_Service", "Internet_Type",
    "Online_Security", "Online_Backup", "Device_Protection_Plan",
    "Premium_Support", "Streaming_TV", "Streaming_Movies", "Streaming_Music",
    "Unlimited_Data", "Contract", "Paperless_Billing", "Payment_Method"
]

X = hist_df[num_features + cat_features]
y = hist_df["Is_Churned"]

X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.20, random_state=42, stratify=y
)

preprocessor = ColumnTransformer([
    ("num", Pipeline([
        ("imputer", SimpleImputer(strategy="median")),
        ("scaler", StandardScaler())
    ]), num_features),
    ("cat", Pipeline([
        ("imputer", SimpleImputer(strategy="most_frequent")),
        ("ohe", OneHotEncoder(handle_unknown="ignore"))
    ]), cat_features)
])

models = {
    "Logistic Regression (Balanced)": LogisticRegression(
        max_iter=1000, class_weight="balanced", random_state=42
    ),
    "Random Forest (Balanced)": RandomForestClassifier(
        n_estimators=200, max_depth=10, min_samples_leaf=5,
        class_weight="balanced", random_state=42, n_jobs=-1
    ),
    "Gradient Boosting": GradientBoostingClassifier(
        n_estimators=150, max_depth=4, learning_rate=0.05, random_state=42
    )
}

cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
metrics_rows = []
roc_data = {}

for name, clf in models.items():
    pipe = Pipeline([("prep", preprocessor), ("clf", clf)])
    cv_res = cross_validate(pipe, X_train, y_train, cv=cv, scoring=["roc_auc", "f1", "recall"])
    pipe.fit(X_train, y_train)
    y_pred = pipe.predict(X_test)
    y_prob = pipe.predict_proba(X_test)[:, 1]
    fpr, tpr, _ = roc_curve(y_test, y_prob)
    roc_data[name] = (fpr, tpr, roc_auc_score(y_test, y_prob))

    metrics_rows.append({
        "Model": name,
        "CV_ROC_AUC": round(cv_res["test_roc_auc"].mean(), 4),
        "Test_Accuracy": round(accuracy_score(y_test, y_pred), 4),
        "Test_Precision": round(precision_score(y_test, y_pred), 4),
        "Test_Recall": round(recall_score(y_test, y_pred), 4),
        "Test_F1": round(f1_score(y_test, y_pred), 4),
        "Test_ROC_AUC": round(roc_auc_score(y_test, y_prob), 4)
    })

metrics_df = pd.DataFrame(metrics_rows)
metrics_df.to_csv("data/processed/model_comparison.csv", index=False)
print("\n=== 2. MODEL COMPARISON (5-Fold CV + 20% Holdout Test) ===")
print(metrics_df.to_string(index=False))

# ============================================================
# 4. Refit Winner (Gradient Boosting) & Score 411 New Joiners
# ============================================================
best_pipe = Pipeline([
    ("prep", preprocessor),
    ("clf", GradientBoostingClassifier(
        n_estimators=150, max_depth=4, learning_rate=0.05, random_state=42
    ))
])
best_pipe.fit(X, y)

join_df["Churn_Probability"] = best_pipe.predict_proba(join_df[num_features + cat_features])[:, 1]
join_df["Churn_Risk_Pct"] = (join_df["Churn_Probability"] * 100).round(1)
join_df["Risk_Tier"] = pd.cut(
    join_df["Churn_Probability"],
    bins=[-0.01, 0.40, 0.70, 1.01],
    labels=["Low Risk (<40%)", "Medium Risk (40-70%)", "High Risk (>=70%)"]
)

def recommend_action(row):
    if row["Churn_Probability"] >= 0.70:
        if row["Contract"] == "Month-to-Month":
            return "Priority Call: Offer 1-Year Discount + Free Security/Support Bundle"
        return "Priority Call: Proactive Retention & Billing Review"
    elif row["Churn_Probability"] >= 0.40:
        return "Automated Outreach: 30-Day Check-In + Add-On Trial Offer"
    return "Standard Onboarding"

join_df["Recommended_Action"] = join_df.apply(recommend_action, axis=1)

scored_cols = [
    "Customer_ID", "State", "Age", "Contract", "Internet_Type",
    "Online_Security", "Premium_Support", "Payment_Method",
    "Clean_Monthly_Charge", "Churn_Risk_Pct", "Risk_Tier", "Recommended_Action"
]
scored_joiners = join_df[scored_cols].sort_values("Churn_Risk_Pct", ascending=False)
scored_joiners.to_csv("data/processed/new_joiners_risk_scored.csv", index=False)

print("\n=== 3. NEW JOINERS RISK TIER SUMMARY (411 Customers) ===")
risk_summary = join_df.groupby("Risk_Tier", observed=False).agg(
    Customers=("Customer_ID", "count"),
    MRR_at_Risk=("Clean_Monthly_Charge", "sum"),
    Avg_Risk_Pct=("Churn_Risk_Pct", "mean")
).round(2)
print(risk_summary)

# ============================================================
# 5. Export 4 Clean Executive Charts to visuals/
# ============================================================
# Chart 1: Contract x Internet Type Churn Rate Heatmap
piv = hist_df.pivot_table(index="Contract", columns="Internet_Type", values="Is_Churned", aggfunc="mean") * 100
piv = piv.reindex(["Month-to-Month", "One Year", "Two Year"])
plt.figure(figsize=(8, 4.5))
sns.heatmap(piv, annot=True, fmt=".1f", cmap="YlOrRd", cbar_kws={"label": "Churn Rate (%)"})
plt.title("Historical Churn Rate (%) by Contract & Internet Type", fontsize=13, fontweight="bold")
plt.tight_layout()
plt.savefig("visuals/01_churn_heatmap_contract_internet.png", dpi=150)
plt.close()

# Chart 2: Protection Add-ons Impact (Internet Users Only)
inet_df = hist_df[hist_df["Internet_Service"] == "Yes"]
addon_rows = []
for col, label in [
    ("Online_Security", "Online Security"),
    ("Premium_Support", "Premium Support"),
    ("Online_Backup", "Online Backup"),
    ("Device_Protection_Plan", "Device Protection")
]:
    for val in ["No", "Yes"]:
        rate = inet_df.loc[inet_df[col] == val, "Is_Churned"].mean() * 100
        addon_rows.append({"Add-On": label, "Subscribed": val, "Churn Rate (%)": rate})
addon_df = pd.DataFrame(addon_rows)
plt.figure(figsize=(8.5, 4.5))
ax = sns.barplot(data=addon_df, x="Add-On", y="Churn Rate (%)", hue="Subscribed", palette=["#d9534f", "#2e8b57"])
for container in ax.containers:
    ax.bar_label(container, fmt="%.1f%%", padding=3, fontsize=9)
plt.title("Churn Rate Drops 2x-3x With Protection Add-Ons (Internet Users)", fontsize=12, fontweight="bold")
plt.ylim(0, 55)
plt.tight_layout()
plt.savefig("visuals/02_addon_retention_impact.png", dpi=150)
plt.close()

# Chart 3: ROC Curve Comparison
plt.figure(figsize=(7.5, 5))
for name, (fpr, tpr, auc) in roc_data.items():
    plt.plot(fpr, tpr, linewidth=2, label=f"{name} (AUC = {auc:.3f})")
plt.plot([0, 1], [0, 1], "k--", alpha=0.5, label="Random Baseline (AUC = 0.500)")
plt.xlabel("False Positive Rate")
plt.ylabel("True Positive Rate (Recall)")
plt.title("ROC Curve Comparison - Leak-Free Churn Classifiers", fontsize=12, fontweight="bold")
plt.legend(loc="lower right")
plt.tight_layout()
plt.savefig("visuals/03_model_roc_comparison.png", dpi=150)
plt.close()

# Chart 4: Top 10 Feature Importances (Gradient Boosting)
feat_names = best_pipe.named_steps["prep"].get_feature_names_out()
clean_names = [f.replace("num__", "").replace("cat__", "").replace("_", " ") for f in feat_names]
imp = pd.Series(best_pipe.named_steps["clf"].feature_importances_, index=clean_names).sort_values(ascending=False).head(10)

plt.figure(figsize=(8.5, 5))
colors = plt.cm.viridis(np.linspace(0.2, 0.85, len(imp)))
bars = plt.barh(imp.index[::-1], (imp.values * 100)[::-1], color=colors[::-1])
plt.bar_label(bars, fmt="%.1f%%", padding=3, fontsize=9)
plt.xlabel("Relative Feature Importance (%)")
plt.title("Top 10 Churn Predictors (Gradient Boosting)", fontsize=12, fontweight="bold")
plt.xlim(0, max(imp.values * 100) * 1.15)
plt.tight_layout()
plt.savefig("visuals/04_top_feature_importances.png", dpi=150)
plt.close()

print("\nDone! Exported 4 CSVs to data/processed/ and 4 charts to visuals/.")