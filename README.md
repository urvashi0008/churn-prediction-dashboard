# Customer Churn Prediction & KPI Dashboard (E-commerce)

Predicts which e-commerce customers are likely to churn, using RFM
segmentation + a classification model, surfaced through an Excel KPI workbook
and a Power BI dashboard.

> Synthetic demo data (reproducible, fixed random seed). Not real transaction data.

## What it does

1. **Data**: synthetic customer + order history with realistic churn drivers
   (order frequency decline, support ticket friction, discount dependency)
2. **RFM segmentation**: Recency/Frequency/Monetary quintile scoring, 6 customer segments
3. **Churn model**: Logistic Regression (interpretable) + Random Forest (higher accuracy),
   evaluated on precision/recall/ROC-AUC -- not just accuracy, since churn is imbalanced (~25%)
4. **Excel KPI workbook**: formula-driven (SUMIFS/COUNTIFS/AVERAGEIFS), not hardcoded numbers
5. **Power BI dashboard**: DAX-measure-driven KPI cards, segment/channel breakdowns, at-risk table

## Churn definition (stated explicitly, always defend this)

A customer is labeled churned if they made no purchase in the 90 days before
the observation date (2026-07-01). This is a standard e-commerce churn window;
changing it changes what "churn rate" means, so it's documented rather than buried.

## A data leakage catch worth mentioning in interviews

The first model version scored ROC-AUC 0.999 -- a red flag, not a win. It
turned out `days_since_last_order` (a feature) was literally the same signal
used to define the churn label. Removing it dropped ROC-AUC to a realistic
~0.87, with `num_orders` and `total_spend` as the dominant, legitimate
predictors. This is a good story to tell: catching leakage rather than
reporting an artificially perfect number.

## Architecture

```
data/
  customers.csv              customer-level features + churn label
  orders.csv                  raw order log (for Power BI star schema / drill-down)
  churn_predictions.csv       customers.csv + RFM scores + model churn_probability + risk_tier

src/
  generate_data.py            synthetic data generator
  rfm_features.py              RFM quintile scoring + segment labeling
  churn_model.py                Logistic Regression + Random Forest, evaluation, scoring

excel/
  build_workbook.py             builds churn_kpi_dashboard.xlsx (formula-driven)
  churn_kpi_dashboard.xlsx       the Excel deliverable

powerbi/
  churn_dataset_for_powerbi.csv  import-ready dataset
  POWER_BI_GUIDE.md               step-by-step DAX measures + visual build guide
```

## Setup

```bash
git clone <your-repo-url>
cd churn-analytics
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt

python src/generate_data.py       # customers.csv, orders.csv
python src/rfm_features.py        # adds RFM scores to customers.csv
python src/churn_model.py         # trains models, prints evaluation, saves churn_predictions.csv
python excel/build_workbook.py    # builds churn_kpi_dashboard.xlsx
```

Open `excel/churn_kpi_dashboard.xlsx` directly, or follow
`powerbi/POWER_BI_GUIDE.md` to build the Power BI version from
`powerbi/churn_dataset_for_powerbi.csv`.

## Design choices worth knowing (interview prep)

- **RFM via quintiles (`pd.qcut`), not fixed thresholds**: adapts to the actual
  data distribution rather than hardcoding "5+ orders = high frequency."
- **Logistic Regression AND Random Forest, not just the best-scoring one**:
  interpretability (a coefficient is a plain effect size a stakeholder can read)
  vs. raw predictive power is a real trade-off worth naming, not hiding.
- **Precision/recall/ROC-AUC over accuracy**: with ~25% churn, a model that
  always predicts "not churned" scores ~75% accuracy while being useless.
- **Excel formulas, not hardcoded values**: every KPI cell is a SUMIFS/COUNTIFS/
  AVERAGEIFS formula referencing the Data sheet, so pasting in new data recalculates
  everything -- verified with zero formula errors via LibreOffice recalculation.
- **Random Forest chosen for final scoring, with the trade-off stated**: in
  practice you'd pick whichever model wins on the metric that matters most for
  the business (here, recall on the churned class, since missing a churner is
  usually costlier than a false alarm) -- not just the higher headline number.
