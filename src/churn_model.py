"""
churn_model.py
--------------
Trains two churn classifiers and compares them:
  1. Logistic Regression -- interpretable baseline (coefficients = direction/size of effect)
  2. Random Forest       -- usually higher accuracy, gives feature importance

WHY BOTH: this is a deliberate interview talking point. Logistic regression
answers "which factors increase churn risk and by how much" in a way you can
explain to a non-technical stakeholder (a coefficient is a plain effect size).
Random Forest usually scores better but is more of a black box -- the
trade-off is interpretability vs. raw predictive power, and stating that
trade-off explicitly is more valuable in an interview than just reporting
whichever number is higher.

WHY PRECISION/RECALL (not just accuracy): churn is imbalanced (~25% positive
class here). A model that always predicts "not churned" would score ~75%
accuracy while being useless. Precision/recall/F1 and the confusion matrix
are the honest way to evaluate this, and ROC-AUC for threshold-independent
comparison.

OUTPUT: prints an evaluation report and saves data/churn_predictions.csv
(every customer + predicted churn probability), which is what an Excel/Power BI
"at-risk customer list" KPI would pull from.
"""

import pandas as pd
import os
from sklearn.model_selection import train_test_split
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import (
    classification_report, roc_auc_score, confusion_matrix
)

CSV_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "customers.csv")
OUTPUT_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "churn_predictions.csv")

FEATURES = [
    "tenure_days", "num_orders", "total_spend", "avg_order_value",
    "support_tickets", "discount_dependency",
]
CATEGORICAL = ["segment", "acquisition_channel"]

# NOTE ON DATA LEAKAGE: `days_since_last_order` is deliberately excluded here.
# The churn label itself is defined as days_since_last_order > 90 (see
# generate_data.py), so including it as a model feature would let the model
# "cheat" by nearly reading the label directly -- it would report near-perfect
# accuracy while learning nothing generalizable. This is a classic churn-modeling
# leakage trap: any feature that is definitionally part of how the label was
# constructed must be excluded. The features kept here (order count, spend,
# support tickets, tenure, discount behavior) are proxies for engagement that
# don't directly encode the label.


def load_and_prepare():
    df = pd.read_csv(CSV_PATH)
    X = df[FEATURES + CATEGORICAL].copy()
    X = pd.get_dummies(X, columns=CATEGORICAL, drop_first=True)
    y = df["churned"]
    return df, X, y


def train_and_evaluate():
    df, X, y = load_and_prepare()

    X_train, X_test, y_train, y_test, idx_train, idx_test = train_test_split(
        X, y, df.index, test_size=0.25, random_state=42, stratify=y
    )

    scaler = StandardScaler()
    X_train_scaled = scaler.fit_transform(X_train)
    X_test_scaled = scaler.transform(X_test)

    # --- Logistic Regression ---
    logreg = LogisticRegression(max_iter=1000, class_weight="balanced")
    logreg.fit(X_train_scaled, y_train)
    logreg_probs = logreg.predict_proba(X_test_scaled)[:, 1]
    logreg_preds = logreg.predict(X_test_scaled)

    print("=" * 60)
    print("LOGISTIC REGRESSION")
    print("=" * 60)
    print(classification_report(y_test, logreg_preds, target_names=["Retained", "Churned"]))
    print(f"ROC-AUC: {roc_auc_score(y_test, logreg_probs):.3f}")
    print("Confusion matrix (rows=actual, cols=predicted):")
    print(confusion_matrix(y_test, logreg_preds))

    # Coefficient interpretation -- the interpretability payoff
    coef_df = pd.DataFrame({
        "feature": X.columns,
        "coefficient": logreg.coef_[0]
    }).sort_values("coefficient", ascending=False)
    print("\nTop churn-increasing factors (positive coefficient = higher churn risk):")
    print(coef_df.head(5).to_string(index=False))
    print("\nTop churn-reducing factors (negative coefficient = lower churn risk):")
    print(coef_df.tail(5).to_string(index=False))

    # --- Random Forest ---
    rf = RandomForestClassifier(n_estimators=200, max_depth=6, random_state=42, class_weight="balanced")
    rf.fit(X_train, y_train)  # tree models don't need scaling
    rf_probs = rf.predict_proba(X_test)[:, 1]
    rf_preds = rf.predict(X_test)

    print("\n" + "=" * 60)
    print("RANDOM FOREST")
    print("=" * 60)
    print(classification_report(y_test, rf_preds, target_names=["Retained", "Churned"]))
    print(f"ROC-AUC: {roc_auc_score(y_test, rf_probs):.3f}")
    print("Confusion matrix (rows=actual, cols=predicted):")
    print(confusion_matrix(y_test, rf_preds))

    importance_df = pd.DataFrame({
        "feature": X.columns,
        "importance": rf.feature_importances_
    }).sort_values("importance", ascending=False)
    print("\nFeature importance (Random Forest):")
    print(importance_df.head(8).to_string(index=False))

    # --- Score ALL customers with the Random Forest model (chosen for deployment) ---
    # In practice, pick whichever model wins on the metric that matters for the
    # business (here: recall on the Churned class, since missing a churner is
    # usually costlier than a false alarm). Random Forest is used here as the
    # scoring model; swap this line if Logistic Regression wins on your data.
    all_probs = rf.predict_proba(X)[:, 1]
    df["churn_probability"] = all_probs.round(3)
    df["risk_tier"] = pd.cut(
        df["churn_probability"], bins=[0, 0.3, 0.6, 1.0],
        labels=["Low", "Medium", "High"], include_lowest=True
    )
    df.to_csv(OUTPUT_PATH, index=False)
    print(f"\nSaved churn probabilities for all {len(df)} customers -> {OUTPUT_PATH}")

    return df


if __name__ == "__main__":
    train_and_evaluate()
