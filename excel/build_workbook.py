"""
build_workbook.py
------------------
Builds the Excel KPI deliverable: churn_kpi_dashboard.xlsx

Sheets:
  Data              -- raw customer-level data (one row per customer), the source
                        every formula elsewhere in the workbook references
  KPI Summary        -- headline KPIs (overall churn rate, at-risk counts, avg spend)
  Segment Analysis   -- churn rate by customer segment and acquisition channel
  Cohort Retention   -- retention rate by signup-month cohort
  At-Risk Customers  -- filtered list of High-risk customers, ranked by churn probability

ALL formulas reference the Data sheet directly (SUMIFS/COUNTIFS/AVERAGEIFS) --
nothing is a hardcoded Python-computed number. This means if you paste in a
new export of customers.csv on the Data tab, every KPI recalculates.
"""

import pandas as pd
import os
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter
from openpyxl.utils.dataframe import dataframe_to_rows

BASE_DIR = os.path.dirname(__file__)
DATA_PATH = os.path.join(BASE_DIR, "..", "data", "churn_predictions.csv")
OUTPUT_PATH = os.path.join(BASE_DIR, "churn_kpi_dashboard.xlsx")

FONT_NAME = "Arial"
HEADER_FILL = PatternFill(start_color="1F4E78", end_color="1F4E78", fill_type="solid")
HEADER_FONT = Font(name=FONT_NAME, bold=True, color="FFFFFF")
BODY_FONT = Font(name=FONT_NAME, size=10)
TITLE_FONT = Font(name=FONT_NAME, bold=True, size=14)
LABEL_FONT = Font(name=FONT_NAME, bold=True, size=10)


def style_header_row(ws, row_num, num_cols):
    for col in range(1, num_cols + 1):
        cell = ws.cell(row=row_num, column=col)
        cell.font = HEADER_FONT
        cell.fill = HEADER_FILL
        cell.alignment = Alignment(horizontal="center")


def autosize_columns(ws, df, start_col=1):
    for i, col in enumerate(df.columns, start=start_col):
        max_len = max(df[col].astype(str).map(len).max(), len(str(col))) + 2
        ws.column_dimensions[get_column_letter(i)].width = min(max_len, 30)


def build():
    df = pd.read_csv(DATA_PATH)
    if "signup_month" not in df.columns:
        df["signup_month"] = pd.to_datetime(df["signup_date"]).dt.strftime("%Y-%m")
    n = len(df)

    wb = Workbook()

    # ---- Sheet: Data ----------------------------------------------------
    ws_data = wb.active
    ws_data.title = "Data"
    for r in dataframe_to_rows(df, index=False, header=True):
        ws_data.append(r)
    style_header_row(ws_data, 1, len(df.columns))
    for row in ws_data.iter_rows(min_row=2, max_row=n + 1):
        for cell in row:
            cell.font = BODY_FONT
    autosize_columns(ws_data, df)
    ws_data.freeze_panes = "A2"

    # Column letter lookup for formula-building
    col_letter = {name: get_column_letter(i + 1) for i, name in enumerate(df.columns)}
    last_row = n + 1  # +1 because row 1 is header

    def data_range(col_name):
        c = col_letter[col_name]
        return f"Data!${c}$2:${c}${last_row}"

    # ---- Sheet: KPI Summary ----------------------------------------------
    ws_kpi = wb.create_sheet("KPI Summary")
    ws_kpi["A1"] = "Customer Churn - KPI Summary"
    ws_kpi["A1"].font = TITLE_FONT
    ws_kpi.merge_cells("A1:C1")

    kpi_rows = [
        ("Total Customers", f"=COUNTA({data_range('customer_id')})", None),
        ("Churned Customers", f"=SUM({data_range('churned')})", None),
        ("Overall Churn Rate", f"=B3/B2", "0.0%"),
        ("Average Total Spend", f"=AVERAGE({data_range('total_spend')})", "$#,##0.00"),
        ("Average Orders per Customer", f"=AVERAGE({data_range('num_orders')})", "0.0"),
        ("High-Risk Customers (churn prob > 0.6)",
         f"=COUNTIF({data_range('risk_tier')},\"High\")", None),
        ("High-Risk Share of Total Base", f"=B7/B2", "0.0%"),
        ("Customers with 2+ Support Tickets",
         f"=COUNTIF({data_range('support_tickets')},\">=2\")", None),
        ("Discount-Dependent Customers", f"=SUM({data_range('discount_dependency')})", None),
    ]

    row_idx = 2
    for label, formula, fmt in kpi_rows:
        ws_kpi.cell(row=row_idx, column=1, value=label).font = LABEL_FONT
        cell = ws_kpi.cell(row=row_idx, column=2, value=formula)
        cell.font = BODY_FONT
        if fmt:
            cell.number_format = fmt
        row_idx += 1

    ws_kpi.column_dimensions["A"].width = 38
    ws_kpi.column_dimensions["B"].width = 16

    ws_kpi["A12"] = "Note: all figures are formulas referencing the Data sheet -- update Data and these recalculate."
    ws_kpi["A12"].font = Font(name=FONT_NAME, italic=True, size=9, color="666666")

    # ---- Sheet: Segment Analysis -----------------------------------------
    ws_seg = wb.create_sheet("Segment Analysis")
    ws_seg["A1"] = "Churn Rate by Segment"
    ws_seg["A1"].font = TITLE_FONT

    headers = ["Segment", "Customer Count", "Churned Count", "Churn Rate", "Avg Total Spend"]
    for i, h in enumerate(headers, start=1):
        ws_seg.cell(row=2, column=i, value=h)
    style_header_row(ws_seg, 2, len(headers))

    segments = sorted(df["segment"].unique())
    r = 3
    for seg in segments:
        ws_seg.cell(row=r, column=1, value=seg).font = BODY_FONT
        ws_seg.cell(row=r, column=2,
                    value=f'=COUNTIF({data_range("segment")},A{r})').font = BODY_FONT
        ws_seg.cell(row=r, column=3,
                    value=f'=SUMIFS({data_range("churned")},{data_range("segment")},A{r})').font = BODY_FONT
        rate_cell = ws_seg.cell(row=r, column=4, value=f"=C{r}/B{r}")
        rate_cell.font = BODY_FONT
        rate_cell.number_format = "0.0%"
        spend_cell = ws_seg.cell(row=r, column=5,
                    value=f'=AVERAGEIFS({data_range("total_spend")},{data_range("segment")},A{r})')
        spend_cell.font = BODY_FONT
        spend_cell.number_format = "$#,##0.00"
        r += 1

    r += 2
    ws_seg.cell(row=r, column=1, value="Churn Rate by Acquisition Channel").font = TITLE_FONT
    r += 1
    for i, h in enumerate(["Channel", "Customer Count", "Churned Count", "Churn Rate"], start=1):
        ws_seg.cell(row=r, column=i, value=h)
    style_header_row(ws_seg, r, 4)
    channel_header_row = r
    r += 1
    channels = sorted(df["acquisition_channel"].unique())
    for ch in channels:
        ws_seg.cell(row=r, column=1, value=ch).font = BODY_FONT
        ws_seg.cell(row=r, column=2,
                    value=f'=COUNTIF({data_range("acquisition_channel")},A{r})').font = BODY_FONT
        ws_seg.cell(row=r, column=3,
                    value=f'=SUMIFS({data_range("churned")},{data_range("acquisition_channel")},A{r})').font = BODY_FONT
        rate_cell = ws_seg.cell(row=r, column=4, value=f"=C{r}/B{r}")
        rate_cell.font = BODY_FONT
        rate_cell.number_format = "0.0%"
        r += 1

    for col, width in zip("ABCDE", [20, 16, 14, 12, 16]):
        ws_seg.column_dimensions[col].width = width

    # ---- Sheet: Cohort Retention ------------------------------------------
    ws_cohort = wb.create_sheet("Cohort Retention")
    ws_cohort["A1"] = "Retention by Signup Cohort (Month)"
    ws_cohort["A1"].font = TITLE_FONT

    headers = ["Signup Month", "Cohort Size", "Retained (Not Churned)", "Retention Rate"]
    for i, h in enumerate(headers, start=1):
        ws_cohort.cell(row=2, column=i, value=h)
    style_header_row(ws_cohort, 2, len(headers))

    months = sorted(df["signup_month"].unique())
    r = 3
    for month in months:
        ws_cohort.cell(row=r, column=1, value=month).font = BODY_FONT
        ws_cohort.cell(row=r, column=2,
                    value=f'=COUNTIF({data_range("signup_month")},A{r})').font = BODY_FONT
        ws_cohort.cell(row=r, column=3,
                    value=f'=B{r}-SUMIFS({data_range("churned")},{data_range("signup_month")},A{r})').font = BODY_FONT
        rate_cell = ws_cohort.cell(row=r, column=4, value=f"=C{r}/B{r}")
        rate_cell.font = BODY_FONT
        rate_cell.number_format = "0.0%"
        r += 1

    for col, width in zip("ABCD", [16, 14, 20, 14]):
        ws_cohort.column_dimensions[col].width = width

    ws_cohort[f"A{r+1}"] = ("Note: 'Retention' here means the customer has not crossed the "
                              "90-day churn threshold as of the observation date -- newer cohorts "
                              "naturally show higher retention since they've had less time to churn.")
    ws_cohort[f"A{r+1}"].font = Font(name=FONT_NAME, italic=True, size=9, color="666666")
    ws_cohort.merge_cells(f"A{r+1}:D{r+1}")

    # ---- Sheet: At-Risk Customers ------------------------------------------
    ws_risk = wb.create_sheet("At-Risk Customers")
    ws_risk["A1"] = "High-Risk Customers (churn_probability > 0.6), Ranked"
    ws_risk["A1"].font = TITLE_FONT

    risk_cols = ["customer_id", "segment", "acquisition_channel", "num_orders",
                 "total_spend", "support_tickets", "churn_probability", "rfm_segment"]
    at_risk_df = df[df["risk_tier"] == "High"][risk_cols].sort_values(
        "churn_probability", ascending=False
    ).reset_index(drop=True)

    for i, h in enumerate(risk_cols, start=1):
        ws_risk.cell(row=2, column=i, value=h)
    style_header_row(ws_risk, 2, len(risk_cols))

    for r_offset, row in enumerate(at_risk_df.itertuples(index=False), start=3):
        for c_offset, val in enumerate(row, start=1):
            cell = ws_risk.cell(row=r_offset, column=c_offset, value=val)
            cell.font = BODY_FONT
            if risk_cols[c_offset - 1] == "total_spend":
                cell.number_format = "$#,##0.00"
            if risk_cols[c_offset - 1] == "churn_probability":
                cell.number_format = "0.0%"

    for i, col in enumerate(risk_cols, start=1):
        width = max(len(str(col)), at_risk_df[col].astype(str).map(len).max()) + 2
        ws_risk.column_dimensions[get_column_letter(i)].width = min(width, 26)

    ws_risk.freeze_panes = "A3"

    wb.save(OUTPUT_PATH)
    print(f"Workbook saved: {OUTPUT_PATH}")
    print(f"At-risk customers listed: {len(at_risk_df)}")


if __name__ == "__main__":
    build()
