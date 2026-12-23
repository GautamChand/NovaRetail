"""Run from backend with python -m scripts.prepare_sales."""
import argparse
import os
from pathlib import Path

import numpy as np
import pandas as pd


def demo():
    rng = np.random.default_rng(42)
    dates = pd.date_range("2025-12-21", periods=365)
    items = {"Studio headphones": 89, "Travel speaker": 49, "USB-C hub": 35,
             "Desk lamp": 42, "Wireless mouse": 24, "Compact keyboard": 65}
    rows = []
    for i, (name, price) in enumerate(items.items()):
        demand = (21 - i * 2) * (1 + .35 * (dates.dayofweek >= 5)
                                 + np.linspace(0, .45, len(dates)))
        for day, qty in zip(dates, rng.poisson(demand)):
            rows.append((len(rows)+1, day, f"NR-{101+i}", name, qty, price*qty))
    return pd.DataFrame(rows, columns="id date sku name units revenue".split())


def prepare(raw):
    df = raw.drop_duplicates().copy()
    df["date"] = pd.to_datetime(df.date, utc=True).dt.tz_localize(None).dt.normalize()
    for col in ("sku", "name"):
        df[col] = df[col].astype("string").str.strip().replace("", pd.NA)
    for col in ("units", "revenue"):
        df[col] = pd.to_numeric(df[col], errors="raise")
    if (df.empty or df.isna().any().any() or df.id.duplicated().any()
            or not np.isfinite(df[["units", "revenue"]]).all().all()
            or (df[["units", "revenue"]] < 0).any().any() or (df.units % 1).any()):
        raise ValueError("Check missing fields, conflicting line IDs or invalid sales")
    result = []
    for sku, group in df.groupby("sku"):
        daily = group.groupby("date")[["units", "revenue"]].sum()
        daily = daily.reindex(pd.date_range(daily.index.min(), df.date.max()), fill_value=0)
        history = daily.units.shift(1)
        window = history.rolling(28, min_periods=7)
        daily["lag_1"] = history
        daily["lag_7"] = daily.units.shift(7)
        daily["mean_7"] = history.rolling(7).mean()
        daily["spike"] = daily.units > window.mean() + 3 * window.std()
        daily["sku"] = sku
        daily["name"] = group.sort_values("date").name.iloc[-1]
        result.append(daily.rename_axis("date").reset_index())
    return pd.concat(result, ignore_index=True)


def main():
    parser = argparse.ArgumentParser()
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--csv")
    source.add_argument("--neon", action="store_true")
    args = parser.parse_args()
    if args.neon:
        from sqlalchemy import create_engine, text
        engine = create_engine(os.environ["DATABASE_URL"], connect_args={"sslmode": "require"})
        with engine.connect() as conn:
            raw = pd.read_sql(text("""
                SELECT i.id, o.order_date AS date, p.sku, p.name,
                       i.quantity AS units, i.line_total AS revenue
                FROM sales_order_items i JOIN products p ON p.id=i.product_id
                JOIN sales_orders o ON o.id=i.sales_order_id
                WHERE o.status IN ('delivered','completed')
            """), conn)
    elif args.csv:
        raw = pd.read_csv(args.csv, dtype={"sku": str, "id": str})
    else:
        raw = demo()
    data = prepare(raw)
    if not (args.csv or args.neon):
        target = Path(__file__).resolve().parents[2] / "frontend" / "demo.json"
        data.to_json(target, orient="records", date_format="iso")
    else:
        target = Path.home() / "NovaRetail" / "daily.csv"
        target.parent.mkdir(exist_ok=True)
        data.to_csv(target, index=False)
        if os.getenv("NOVARETAIL_BUCKET"):
            import boto3
            boto3.client("s3").upload_file(str(target), os.environ["NOVARETAIL_BUCKET"],
                                           "analytics/daily.csv")
    print(len(data), "daily rows written to", target)


if __name__ == "__main__":
    main()

