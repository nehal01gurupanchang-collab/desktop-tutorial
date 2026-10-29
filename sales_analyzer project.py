"""Sales Data Analyzer: clean and summarize a sales CSV, with optional charts."""
from pathlib import Path
import sys

import matplotlib.pyplot as plt
import pandas as pd

REQUIRED_COLUMNS = ["Date", "Product", "Region", "Quantity", "Amount"]
DEFAULT_CSV = Path(__file__).with_name("sales.csv")


def load_sales(csv_path: Path) -> tuple[pd.DataFrame, int, int]:
    """Load a CSV and return (cleaned rows, invalid count, duplicate count)."""
    try:
        raw = pd.read_csv(csv_path)
    except FileNotFoundError:
        raise FileNotFoundError(f"CSV file not found: {csv_path}")
    except pd.errors.EmptyDataError:
        raise ValueError("The CSV file is empty.")

    raw.columns = raw.columns.astype(str).str.strip()
    missing = [column for column in REQUIRED_COLUMNS if column not in raw.columns]
    if missing:
        raise ValueError("Missing required column(s): " + ", ".join(missing))

    data = raw[REQUIRED_COLUMNS].copy()
    data["Date"] = pd.to_datetime(data["Date"], errors="coerce")
    data["Product"] = data["Product"].astype("string").str.strip()
    data["Region"] = data["Region"].astype("string").str.strip()
    data["Quantity"] = pd.to_numeric(data["Quantity"], errors="coerce")
    data["Amount"] = pd.to_numeric(data["Amount"], errors="coerce")

    valid = (
        data["Date"].notna()
        & data["Product"].notna() & data["Product"].ne("")
        & data["Region"].notna() & data["Region"].ne("")
        & data["Quantity"].notna() & data["Quantity"].gt(0)
        & data["Amount"].notna() & data["Amount"].ge(0)
    )
    invalid_count = int((~valid).sum())
    data = data.loc[valid].copy()

    duplicate_mask = data.duplicated(subset=REQUIRED_COLUMNS, keep="first")
    duplicate_count = int(duplicate_mask.sum())
    data = data.loc[~duplicate_mask].copy()
    data["Quantity"] = data["Quantity"].astype(int)
    data["Amount"] = data["Amount"].astype(float)
    return data, invalid_count, duplicate_count


def print_summary(data: pd.DataFrame, invalid: int, duplicates: int) -> None:
    print("\n=== Sales Summary ===")
    print(f"Total Revenue: {data['Amount'].sum():g}")
    print(f"Transactions: {len(data)}")
    print(f"Units sold: {data['Quantity'].sum()}")
    if invalid:
        print(f"Rows skipped: {invalid} invalid row(s)")
    if duplicates:
        print(f"Duplicate rows removed: {duplicates}")
    if data.empty:
        print("No valid sales rows to summarize.")
        return

    product_sales = data.groupby("Product")["Amount"].sum().sort_values(ascending=False)
    print("\nTop 5 selling products (by revenue):")
    print(product_sales.head(5).to_string())


def print_groupings(data: pd.DataFrame) -> None:
    if data.empty:
        print("No valid sales rows to group.")
        return
    print("\n=== Revenue by Product ===")
    print(data.groupby("Product")["Amount"].sum().sort_values(ascending=False).to_string())
    print("\n=== Revenue by Region ===")
    print(data.groupby("Region")["Amount"].sum().sort_values(ascending=False).to_string())
    print("\n=== Revenue by Product and Region ===")
    table = data.pivot_table(index="Product", columns="Region", values="Amount", aggfunc="sum", fill_value=0)
    print(table.to_string())


def plot_charts(data: pd.DataFrame) -> None:
    if data.empty:
        print("No valid sales rows to plot.")
        return
    product_totals = data.groupby("Product")["Amount"].sum().sort_values(ascending=False).head(5)
    daily_totals = data.groupby(data["Date"].dt.date)["Amount"].sum().sort_index()

    figure, (bar_ax, line_ax) = plt.subplots(1, 2, figsize=(13, 5))
    product_totals.sort_values().plot(kind="barh", ax=bar_ax, color="#3977b8")
    bar_ax.set_title("Top Products by Revenue")
    bar_ax.set_xlabel("Revenue")
    bar_ax.set_ylabel("Product")
    line_ax.plot(daily_totals.index.astype(str), daily_totals.values, marker="o", color="#e07a32")
    line_ax.set_title("Daily Revenue")
    line_ax.set_xlabel("Date")
    line_ax.set_ylabel("Revenue")
    line_ax.tick_params(axis="x", rotation=35)
    figure.tight_layout()
    plt.show()


def analyze(csv_path: Path, choice: str) -> None:
    data, invalid, duplicates = load_sales(csv_path)
    if choice in ("1", "3"):
        print_summary(data, invalid, duplicates)
    if choice in ("2", "3"):
        print_groupings(data)
        plot_charts(data)


def main() -> None:
    csv_path = Path(sys.argv[1]).expanduser() if len(sys.argv) > 1 else DEFAULT_CSV
    if len(sys.argv) > 2:
        print(f"Usage: python {Path(__file__).name} [path-to-sales.csv]")
        raise SystemExit(2)
    print("Sales Data Analyzer")
    print(f"CSV: {csv_path}")
    print("1. Summary (revenue, transactions, units, top 5)")
    print("2. Group by product and region + charts")
    print("3. Show all")
    choice = input("Choose an option [1-3]: ").strip()
    if choice not in {"1", "2", "3"}:
        print("Please enter 1, 2, or 3.")
        raise SystemExit(2)
    try:
        analyze(csv_path, choice)
    except (FileNotFoundError, ValueError, pd.errors.ParserError) as error:
        print(f"Error: {error}")
        raise SystemExit(1) from error


if __name__ == "__main__":
    main()
