"""
rfm_features.py
-----------------
Computes RFM (Recency, Frequency, Monetary) scores -- a standard, widely
recognized customer segmentation technique. Each dimension is scored 1-5
using quintiles (pandas.qcut), then combined into an RFM segment label.

WHY QUINTILES (not fixed thresholds): quintile-based scoring adapts to
whatever the actual data distribution is, rather than hardcoding "more
than 5 orders = high frequency" which may not generalize across datasets.
This is the standard approach in retail/e-commerce analytics.

Adds these columns to customers.csv:
  recency_score, frequency_score, monetary_score, rfm_score, rfm_segment
"""

import pandas as pd
import os

CSV_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "customers.csv")


def score_quintile(series, reverse=False):
    """Returns 1-5 score per value. reverse=True means lower raw value = higher score
    (used for recency, where FEWER days since last order = better)."""
    try:
        scores = pd.qcut(series, 5, labels=False, duplicates="drop") + 1
    except ValueError:
        # Not enough distinct values for 5 bins -- fall back to rank-based bins
        scores = pd.qcut(series.rank(method="first"), 5, labels=False, duplicates="drop") + 1
    if reverse:
        scores = (scores.max() + 1) - scores
    return scores


def rfm_segment_label(row):
    r, f, m = row["recency_score"], row["frequency_score"], row["monetary_score"]
    if r >= 4 and f >= 4 and m >= 4:
        return "Champions"
    elif r >= 4 and f >= 3:
        return "Loyal Customers"
    elif r <= 2 and f >= 4:
        return "At Risk (High Value)"
    elif r <= 2 and f <= 2:
        return "Lost / Churned"
    elif r >= 4 and f <= 2:
        return "New / Low Engagement"
    else:
        return "Needs Attention"


def enrich_with_rfm():
    df = pd.read_csv(CSV_PATH)

    # Recency: fewer days since last order = higher score (reverse=True)
    df["recency_score"] = score_quintile(df["days_since_last_order"], reverse=True)
    df["frequency_score"] = score_quintile(df["num_orders"])
    df["monetary_score"] = score_quintile(df["total_spend"])

    df["rfm_score"] = df["recency_score"] + df["frequency_score"] + df["monetary_score"]
    df["rfm_segment"] = df.apply(rfm_segment_label, axis=1)

    df.to_csv(CSV_PATH, index=False)
    return df


if __name__ == "__main__":
    df = enrich_with_rfm()
    print("RFM segment distribution:")
    print(df["rfm_segment"].value_counts().to_string())
    print("\nChurn rate by RFM segment:")
    print((df.groupby("rfm_segment")["churned"].mean() * 100).round(1).to_string())
