"""
RFM Customer Analytics Pipeline
=================================

End-to-end retail analytics workflow that synthesizes transactional data,
persists it to SQLite, computes Recency-Frequency-Monetary (RFM) scores,
assigns behavioral cohorts, and exports an executive dashboard chart.

Designed to run fully self-contained with no external file dependencies.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

RANDOM_SEED = 42
NUM_TRANSACTIONS = 5_000
NUM_CUSTOMERS = 800
DB_PATH = Path("customer_database.db")
CHART_PATH = Path("rfm_dashboard.png")
CHART_WIDTH = 1100
CHART_HEIGHT = 520
CHART_SCALE = 2


# ---------------------------------------------------------------------------
# 1. Data Synthesis Layer
# ---------------------------------------------------------------------------

def generate_synthetic_transactions(
    n_records: int = NUM_TRANSACTIONS,
    n_customers: int = NUM_CUSTOMERS,
    seed: int = RANDOM_SEED,
) -> pd.DataFrame:
    """
    Generate a synthetic retail transaction dataset spanning the last 365 days.

    Returns a DataFrame with CustomerID, InvoiceDate, Quantity, UnitPrice,
    and computed TotalSpend columns.
    """
    print(f"[1/5] Synthesizing {n_records:,} transactional records...")

    rng = np.random.default_rng(seed)

    end_date = pd.Timestamp.today().normalize()
    start_date = end_date - pd.Timedelta(days=364)

    customer_ids = rng.integers(1, n_customers + 1, size=n_records)
    invoice_dates = start_date + pd.to_timedelta(
        rng.integers(0, 365, size=n_records), unit="D"
    ) + pd.to_timedelta(rng.integers(0, 24, size=n_records), unit="h")

    quantities = rng.integers(1, 21, size=n_records)
    unit_prices = np.round(rng.uniform(2.0, 150.0, size=n_records), 2)

    df = pd.DataFrame(
        {
            "CustomerID": customer_ids,
            "InvoiceDate": invoice_dates,
            "Quantity": quantities,
            "UnitPrice": unit_prices,
        }
    )

    df["TotalSpend"] = df["Quantity"] * df["UnitPrice"]
    df = df.sort_values(["CustomerID", "InvoiceDate"]).reset_index(drop=True)

    print(
        f"      -> Generated {len(df):,} rows across "
        f"{df['CustomerID'].nunique():,} unique customers "
        f"({start_date.date()} to {end_date.date()})."
    )
    return df


# ---------------------------------------------------------------------------
# 2. SQLite Storage Layer
# ---------------------------------------------------------------------------

def persist_transactions(df: pd.DataFrame, db_path: Path = DB_PATH) -> None:
    """Write raw transactions to SQLite, replacing any existing table."""
    print(f"[2/5] Persisting transactions to SQLite ({db_path})...")

    with sqlite3.connect(db_path) as conn:
        df.to_sql("transactions", conn, if_exists="replace", index=False)

    print(f"      -> Table 'transactions' written ({len(df):,} rows).")


# ---------------------------------------------------------------------------
# 3. Analytical Layer — RFM Metrics & Quintile Scoring
# ---------------------------------------------------------------------------

def compute_rfm_scores(
    db_path: Path = DB_PATH,
) -> tuple[pd.DataFrame, pd.Timestamp]:
    """
    Load transactions from SQLite and compute RFM metrics with quintile scores.

    Recency is inversely scored: fewer days since last purchase yields a
    higher R_Score (5 = most recent).
    """
    print("[3/5] Computing RFM metrics from SQLite warehouse simulation...")

    with sqlite3.connect(db_path) as conn:
        transactions = pd.read_sql_query(
            "SELECT CustomerID, InvoiceDate, Quantity, UnitPrice, TotalSpend "
            "FROM transactions",
            conn,
            parse_dates=["InvoiceDate"],
        )

    snapshot_date = transactions["InvoiceDate"].max().normalize() + pd.Timedelta(days=1)

    rfm = (
        transactions.groupby("CustomerID")
        .agg(
            Recency=("InvoiceDate", lambda x: (snapshot_date - x.max()).days),
            Frequency=("InvoiceDate", "count"),
            Monetary=("TotalSpend", "sum"),
        )
        .reset_index()
    )

    # Quintile scoring via pd.qcut (1 = lowest, 5 = highest within metric)
    rfm["R_Score"] = pd.qcut(
        rfm["Recency"].rank(method="first"),
        q=5,
        labels=[5, 4, 3, 2, 1],
    ).astype(int)

    rfm["F_Score"] = pd.qcut(
        rfm["Frequency"].rank(method="first"),
        q=5,
        labels=[1, 2, 3, 4, 5],
    ).astype(int)

    rfm["M_Score"] = pd.qcut(
        rfm["Monetary"].rank(method="first"),
        q=5,
        labels=[1, 2, 3, 4, 5],
    ).astype(int)

    print(
        f"      -> RFM computed for {len(rfm):,} customers "
        f"(snapshot date: {snapshot_date.date()})."
    )
    return rfm, snapshot_date


# ---------------------------------------------------------------------------
# 4. Behavioral Cohort Segmentation
# ---------------------------------------------------------------------------

def assign_behavioral_cohorts(rfm: pd.DataFrame) -> pd.DataFrame:
    """
    Map customers to strategic cohorts based on R_Score and F_Score.

    Rules are evaluated in priority order so overlapping conditions resolve
    to the most specific segment label.
    """
    print("[4/5] Assigning behavioral cohort segments...")

    conditions = [
        (rfm["R_Score"] >= 4) & (rfm["F_Score"] >= 4),
        (rfm["R_Score"] >= 3) & (rfm["F_Score"] >= 3),
        (rfm["R_Score"] >= 4) & (rfm["F_Score"] <= 2),
        (rfm["R_Score"] <= 2) & (rfm["F_Score"] >= 4),
        (rfm["R_Score"] <= 2) & (rfm["F_Score"] <= 2),
    ]
    choices = [
        "Champions / Power Users",
        "Loyal Customers",
        "Recent / New Onboarded",
        "At Risk / High Volatility",
        "Dormant / High Churn Risk",
    ]

    rfm = rfm.copy()
    rfm["Cohort"] = np.select(conditions, choices, default="Nurture Required")

    cohort_counts = rfm["Cohort"].value_counts()
    for cohort, count in cohort_counts.items():
        print(f"      -> {cohort}: {count:,} customers")

    return rfm


def persist_rfm_analysis(rfm: pd.DataFrame, db_path: Path = DB_PATH) -> None:
    """Save the final RFM analytics table back to SQLite."""
    with sqlite3.connect(db_path) as conn:
        rfm.to_sql("rfm_analysis", conn, if_exists="replace", index=False)

    print(f"      -> Table 'rfm_analysis' written ({len(rfm):,} rows).")


# ---------------------------------------------------------------------------
# 5. Executive Visualization
# ---------------------------------------------------------------------------

def build_cohort_summary(rfm: pd.DataFrame) -> pd.DataFrame:
    """Aggregate customer counts and percentages per behavioral cohort."""
    summary = (
        rfm.groupby("Cohort", as_index=False)
        .size()
        .rename(columns={"size": "CustomerCount"})
    )
    total = summary["CustomerCount"].sum()
    summary["Percentage"] = summary["CustomerCount"] / total * 100
    summary["Label"] = summary.apply(
        lambda row: (
            f"{row['CustomerCount']:,} users ({row['Percentage']:.1f}%)"
        ),
        axis=1,
    )

    # Order cohorts by count descending for a clean executive read
    summary = summary.sort_values("CustomerCount", ascending=True)
    return summary


def export_rfm_dashboard(
    summary: pd.DataFrame,
    snapshot_date: pd.Timestamp,
    output_path: Path = CHART_PATH,
) -> None:
    """
    Build and export a publication-quality horizontal bar chart of cohort
    distribution using Plotly Express.
    """
    print(f"[5/5] Building executive dashboard and exporting to {output_path}...")

    fig = px.bar(
        summary,
        x="CustomerCount",
        y="Cohort",
        orientation="h",
        text="Label",
        color="CustomerCount",
        color_continuous_scale="Teal",
    )

    fig.update_traces(
        textposition="outside",
        cliponaxis=False,
        marker_line_width=0,
    )

    fig.update_layout(
        template="plotly_white",
        title={
            "text": (
                "<b>Customer Behavioral Cohort Distribution — RFM Segmentation</b>"
                "<br><sup style='color:#6B7280;font-size:12px;'>"
                "Automated pipeline: synthetic retail transactions persisted in "
                "SQLite, scored via Recency-Frequency-Monetary quintiles "
                f"(snapshot {snapshot_date.date()}), and segmented into "
                "strategic cohorts using Python &amp; Pandas."
                "</sup>"
            ),
            "x": 0,
            "xanchor": "left",
            "font": {"size": 20, "color": "#111827"},
        },
        xaxis_title="Number of Customers",
        yaxis_title="",
        showlegend=False,
        coloraxis_showscale=False,
        margin={"l": 220, "r": 160, "t": 110, "b": 60},
        plot_bgcolor="white",
        paper_bgcolor="white",
        font={"family": "Arial, Helvetica, sans-serif", "color": "#374151"},
    )

    # Remove vertical gridlines; retain subtle horizontal guides on value axis
    fig.update_xaxes(
        showgrid=True,
        gridcolor="#E5E7EB",
        gridwidth=1,
        zeroline=False,
    )
    fig.update_yaxes(showgrid=False)

    fig.write_image(
        str(output_path),
        width=CHART_WIDTH,
        height=CHART_HEIGHT,
        scale=CHART_SCALE,
    )

    print(f"      -> Dashboard saved ({CHART_WIDTH}x{CHART_HEIGHT}, scale={CHART_SCALE}).")


# ---------------------------------------------------------------------------
# Pipeline Orchestration
# ---------------------------------------------------------------------------

def run_pipeline() -> None:
    """Execute the full RFM data processing and analytics pipeline."""
    print("=" * 72)
    print("RFM CUSTOMER ANALYTICS PIPELINE — START")
    print("=" * 72)

    transactions = generate_synthetic_transactions()
    persist_transactions(transactions)

    rfm, snapshot_date = compute_rfm_scores()
    rfm = assign_behavioral_cohorts(rfm)
    persist_rfm_analysis(rfm)

    summary = build_cohort_summary(rfm)
    export_rfm_dashboard(summary, snapshot_date)

    print("=" * 72)
    print("PIPELINE COMPLETE")
    print(f"  Database : {DB_PATH.resolve()}")
    print(f"  Dashboard: {CHART_PATH.resolve()}")
    print("=" * 72)


if __name__ == "__main__":
    run_pipeline()
