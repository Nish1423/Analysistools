import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

# -------------------
# User settings
# -------------------
EXCEL_PATH = "../Excel files/T-1,2 complete discharge h3.xlsx"
SHEETname = "Sheet4"
AVG_MODE = "monthly"  # options: "monthly", "yearly", "two_year"

def load_data(path: str, sheet: str) -> pd.DataFrame:
    df = pd.read_excel(path, sheet_name=sheet, engine="openpyxl")
    df.columns = [str(c).strip() for c in df.columns]
    required = ["T12date", "T12cs", "T12h3", "Date(1)", "Cs-137(1)", "H-3(1)"]
    missing = [c for c in required if c not in df.columns]
    if missing:
        raise ValueError(f"Missing required columns: {missing}")
    df["T12date"] = pd.to_datetime(df["T12date"], errors="coerce")
    df["Date(1)"] = pd.to_datetime(df["Date(1)"], errors="coerce")
    return df

def aggregate_data(df: pd.DataFrame, mode: str = "monthly") -> pd.DataFrame:
    """Aggregate as monthly, yearly, or two-year means and compute ratios."""
    if mode not in ["monthly", "yearly", "two_year"]:
        raise ValueError("AVG_MODE must be 'monthly', 'yearly', or 'two_year'")

    def add_period(col: pd.Series, kind: str):
        s = pd.to_datetime(col, errors="coerce")
        if kind == "monthly":
            return s.dt.to_period("M").dt.to_timestamp()
        elif kind == "yearly":
            return s.dt.to_period("Y").dt.to_timestamp()
        else:  # two_year
            # Bin years into 2-year windows anchored at even years (e.g., 2011-2012 -> 2011-01-01)
            y = s.dt.year
            start_year = (y // 2) * 2  # 2011->2010, 2012->2012, 2013->2012, etc.
            # Anchor bins at the start of the two-year window
            return pd.to_datetime(dict(year=start_year, month=1, day=1))

    # T12 data
    t12 = df.dropna(subset=["T12date"]).copy()
    t12["Period"] = add_period(t12["T12date"], mode)
    t12g = t12.groupby("Period", as_index=False)[["T12cs", "T12h3"]].mean()

    # (1) data
    one = df.dropna(subset=["Date(1)"]).copy()
    one["Period"] = add_period(one["Date(1)"], mode)
    oneg = one.groupby("Period", as_index=False)[["Cs-137(1)", "H-3(1)"]].mean()

    merged = pd.merge(oneg, t12g, on="Period", how="inner")

    merged["Cs_ratio"] = merged["Cs-137(1)"] / merged["T12cs"]
    merged["H3_ratio"] = merged["H-3(1)"] / merged["T12h3"]
    merged.replace([np.inf, -np.inf], np.nan, inplace=True)
    merged.sort_values("Period", inplace=True)
    return merged

def plot_ratios(merged: pd.DataFrame, mode: str):
    plt.figure(figsize=(11, 6))
    plt.plot(merged["Period"], merged["Cs_ratio"], marker="o", label="Cs-137(1) / T12cs")
    plt.plot(merged["Period"], merged["H3_ratio"], marker="s", label="H-3(1) / T12h3")
    plt.xlabel("2-Year Period" if mode == "two_year" else ("Year" if mode == "yearly" else "Month"))
    plt.ylabel("Ratio")
    plt.title(("Two-Year" if mode == "two_year" else mode.capitalize()) + " Ratios: Cs-137(1)/T12cs and H-3(1)/T12h3")
    plt.grid(True, linestyle="--", linewidth=0.5)
    plt.legend()
    plt.xticks(rotation=45)
    plt.tight_layout()
    plt.show()

def main():
    df = load_data(EXCEL_PATH, SHEETname)
    merged = aggregate_data(df, mode=AVG_MODE)
    plot_ratios(merged, mode=AVG_MODE)

if __name__ == "__main__":
    main()