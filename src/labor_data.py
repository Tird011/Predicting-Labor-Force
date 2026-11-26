from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw" / "psa"
PROCESSED_DIR = ROOT / "data" / "processed"
DOCS_DIR = ROOT / "docs"

MONTH_NUM = {m: i for i, m in enumerate(
    ["January", "February", "March", "April", "May", "June", "July",
     "August", "September", "October", "November", "December"], 1)}


def read_table(prefix, raw_dir=RAW_DIR):
    matches = sorted(Path(raw_dir).glob(f"{prefix}*.csv"))
    if not matches:
        raise FileNotFoundError(f"No file starting with '{prefix}' in {raw_dir}")
    table = pd.read_csv(matches[0], skiprows=1, na_values=["."])
    table = table.dropna(subset=table.columns[2:], how="all").reset_index(drop=True)
    table["Year"] = table.Year.astype(int)
    return table


def load_rounds(prefix, raw_dir=RAW_DIR):
    table = read_table(prefix, raw_dir)
    table = table[table.Month != "Annual"].copy()
    table["MonthNum"] = table.Month.map(MONTH_NUM)
    table["date"] = pd.to_datetime(dict(year=table.Year, month=table.MonthNum, day=1))
    return table.sort_values("date").reset_index(drop=True)
