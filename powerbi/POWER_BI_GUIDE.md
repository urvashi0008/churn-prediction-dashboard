# Power BI Dashboard - Build Guide

`churn_dataset_for_powerbi.csv` is the single import-ready table for this.
Power BI Desktop itself can't be authored by a script (no engine to generate
`.pbix` files programmatically) -- this guide gets you a working dashboard in
about 30 minutes.

## 1. Import

Power BI Desktop → **Get Data → Text/CSV** → select `churn_dataset_for_powerbi.csv` → Load.

## 2. Fix data types (Power Query, before loading)

- `signup_date` → Date
- `churned`, `discount_dependency` → Whole Number (already 0/1)
- `churn_probability` → Decimal Number, format as Percentage
- Everything else auto-detects correctly.

## 3. Add DAX measures

In the Data pane, right-click the table → **New Measure**, add these:

```dax
Total Customers = COUNTROWS('churn_dataset_for_powerbi')

Churned Customers = SUM('churn_dataset_for_powerbi'[churned])

Churn Rate = DIVIDE([Churned Customers], [Total Customers])

High Risk Customers =
CALCULATE(COUNTROWS('churn_dataset_for_powerbi'), 'churn_dataset_for_powerbi'[risk_tier] = "High")

Avg Customer Spend = AVERAGE('churn_dataset_for_powerbi'[total_spend])

Avg Orders Per Customer = AVERAGE('churn_dataset_for_powerbi'[num_orders])
```

## 4. Build the report page

**KPI cards (top row)**: Total Customers · Churn Rate · High Risk Customers · Avg Customer Spend
(drag each measure into a **Card** visual)

**Churn Rate by Segment**: Clustered bar chart -- Axis: `segment`, Value: `Churn Rate` measure

**Churn Rate by Acquisition Channel**: Clustered bar chart -- Axis: `acquisition_channel`, Value: `Churn Rate`

**RFM Segment Distribution**: Donut chart -- Legend: `rfm_segment`, Value: `Total Customers`

**Retention by Signup Cohort**: Line chart -- Axis: `signup_month`, Value: `Churn Rate` (inverse reading: lower = better retention)

**At-Risk Customer Table**: Table visual with columns `customer_id, segment, num_orders, total_spend, churn_probability`, filtered to `risk_tier = "High"`, sorted descending by `churn_probability`

## 5. Add a slicer

Add a **Slicer** visual on `segment` or `acquisition_channel` at the top of the page so the whole dashboard filters interactively -- this is the detail that makes it look like a real BI tool rather than a static chart export, and it's a common ask in interviews ("how would a stakeholder filter this themselves").

## 6. Publish (optional, if you want a shareable link)

**File → Publish → Publish to Power BI** (needs a free Power BI account) gives
you a web link you can put in your portfolio alongside the Streamlit dashboards.

## Talking points if asked about this in an interview

- Why DAX measures instead of calculated columns: measures recalculate based
  on filter context (e.g. respond to the slicer), calculated columns don't --
  this is the standard performance/design trade-off in Power BI modeling.
- Why `churn_probability` comes from the Python model, not computed in Power BI:
  Power BI is for visualization and business-user interaction, not model
  training -- keeping the ML step in Python and feeding Power BI a scored
  output is standard practice, not a shortcut.
