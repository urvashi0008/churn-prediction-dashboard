"""
generate_data.py
----------------
Generates a synthetic e-commerce customer dataset for churn analysis.

WHY SYNTHETIC (not a raw Kaggle download): keeps the project self-contained
and reproducible with no external download dependency, and lets us control
realistic churn drivers (declining order frequency, support ticket friction,
discount dependency) so the resulting model and KPIs tell a coherent story
instead of fitting noise.

CHURN DEFINITION (stated explicitly -- always defend this in interviews):
A customer is labeled "churned" if they have made no purchase in the 90 days
before the observation date. This is a standard e-commerce churn window --
document it, don't hide it, since the definition changes what "churn rate"
even means.

OUTPUT:
  data/customers.csv   -- one row per customer, RFM + behavioral features + churn label
  data/orders.csv       -- one row per order (raw transaction log, for Power BI star schema)
"""

import random
import csv
from datetime import datetime, timedelta

random.seed(42)

OBSERVATION_DATE = datetime(2026, 7, 1)
CHURN_WINDOW_DAYS = 90

SEGMENTS = ["Budget", "Mid-tier", "Premium"]
CATEGORIES = ["Electronics", "Fashion", "Home & Kitchen", "Beauty", "Sports", "Books"]
ACQUISITION_CHANNELS = ["Organic Search", "Paid Social", "Referral", "Email", "Direct"]


def random_date_between(start, end):
    delta = (end - start).days
    return start + timedelta(days=random.randint(0, max(delta, 0)))


def generate_customers(n=1200):
    customers = []
    orders = []
    order_id_counter = 1

    for i in range(1, n + 1):
        cust_id = f"C{i:05d}"
        segment = random.choices(SEGMENTS, weights=[0.5, 0.35, 0.15], k=1)[0]
        channel = random.choice(ACQUISITION_CHANNELS)
        signup_date = random_date_between(datetime(2024, 1, 1), datetime(2026, 4, 1))

        # Segment drives baseline order frequency and value
        if segment == "Budget":
            base_order_value = random.uniform(15, 45)
            order_frequency_days = random.uniform(50, 100)  # avg days between orders
        elif segment == "Mid-tier":
            base_order_value = random.uniform(45, 110)
            order_frequency_days = random.uniform(35, 70)
        else:  # Premium
            base_order_value = random.uniform(110, 300)
            order_frequency_days = random.uniform(20, 45)

        # Support ticket friction increases churn likelihood -- a behavioral signal
        support_tickets = random.choices([0, 1, 2, 3, 4], weights=[40, 25, 15, 12, 8], k=1)[0]
        discount_dependency = random.random() < 0.35  # customer mostly buys on discount

        # A minority of customers are inherently low-engagement regardless of segment
        disengaged = random.random() < 0.2

        # Simulate order history from signup to observation date
        current_date = signup_date
        num_orders = 0
        last_order_date = signup_date
        total_spend = 0.0

        # Friction factors stretch the gap between orders (higher tickets / discount-only -> more likely to drift away)
        drift_factor = 1 + (support_tickets * 0.3) + (0.4 if discount_dependency else 0) + (1.2 if disengaged else 0)

        while current_date < OBSERVATION_DATE:
            gap = order_frequency_days * drift_factor * random.uniform(0.6, 1.6)
            current_date = current_date + timedelta(days=gap)
            if current_date >= OBSERVATION_DATE:
                break
            order_value = round(base_order_value * random.uniform(0.7, 1.4), 2)
            category = random.choice(CATEGORIES)
            orders.append({
                "order_id": f"O{order_id_counter:06d}",
                "customer_id": cust_id,
                "order_date": current_date.strftime("%Y-%m-%d"),
                "order_value": order_value,
                "category": category,
            })
            order_id_counter += 1
            num_orders += 1
            total_spend += order_value
            last_order_date = current_date

        days_since_last_order = (OBSERVATION_DATE - last_order_date).days
        tenure_days = (OBSERVATION_DATE - signup_date).days
        avg_order_value = round(total_spend / num_orders, 2) if num_orders > 0 else 0
        churned = 1 if days_since_last_order > CHURN_WINDOW_DAYS or num_orders == 0 else 0

        customers.append({
            "customer_id": cust_id,
            "segment": segment,
            "acquisition_channel": channel,
            "signup_date": signup_date.strftime("%Y-%m-%d"),
            "tenure_days": tenure_days,
            "num_orders": num_orders,
            "total_spend": round(total_spend, 2),
            "avg_order_value": avg_order_value,
            "days_since_last_order": days_since_last_order,
            "support_tickets": support_tickets,
            "discount_dependency": int(discount_dependency),
            "churned": churned,
        })

    return customers, orders


def save_csv(rows, path):
    with open(path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    customers, orders = generate_customers(n=1200)
    save_csv(customers, "data/customers.csv")
    save_csv(orders, "data/orders.csv")
    churn_rate = sum(c["churned"] for c in customers) / len(customers) * 100
    print(f"Generated {len(customers)} customers, {len(orders)} orders")
    print(f"Overall churn rate: {churn_rate:.1f}%")
