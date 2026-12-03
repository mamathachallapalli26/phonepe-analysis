"""
cleaning.py - Clean the six PhonePe Pulse CSV files.

Usage:
    python cleaning.py                         # reads ./data, writes ./cleaned_data
    python cleaning.py --input data --output cleaned_data
"""
import argparse
import sys
from pathlib import Path

import pandas as pd

# file name -> (key columns that must not be null, numeric columns)
FILES = {
    "aggregated_transaction": (["states", "year", "quarter", "trans_type"], ["trans_counts", "amount"]),
    "aggregated_user": (["states", "year", "quarter", "brand"], ["user_counts", "percentage"]),
    "map_transaction": (["states", "year", "quarter", "district"], ["trans_counts", "amount"]),
    "map_user": (["states", "year", "quarter", "district"], ["registered_user_counts"]),
    "top_transaction": (["states", "year", "quarter", "district"], ["trans_counts", "amount"]),
    "top_user": (["states", "year", "quarter", "district"], ["registered_user_counts"]),
}


def smart_title(text):
    """Title case, but keep small words like 'and' in lower case."""
    words = text.title().split()
    return " ".join(w.lower() if (i > 0 and w.lower() in {"and", "of"}) else w
                    for i, w in enumerate(words))


def clean_state(value):
    """'andaman-&-nicobar-islands' -> 'Andaman & Nicobar Islands'."""
    if pd.isna(value):
        return value
    text = str(value).strip().lower().replace("-", " ")
    text = " ".join(text.split())
    return smart_title(text)


def clean_district(value):
    """'south andaman district' -> 'South Andaman'."""
    if pd.isna(value):
        return value
    text = str(value).strip().lower()
    if text.endswith(" district"):
        text = text[: -len(" district")]
    text = " ".join(text.split())
    return smart_title(text)


def clean_file(df, key_cols, num_cols):
    df = df.copy()
    df.columns = [c.strip() for c in df.columns]
    df = df.loc[:, ~df.columns.str.startswith("Unnamed")]
    df = df.drop_duplicates()
    df = df.dropna(subset=key_cols)

    for col in num_cols + ["year", "quarter"]:
        df[col] = pd.to_numeric(df[col], errors="coerce")
    df = df.dropna(subset=num_cols + ["year", "quarter"])
    df = df[(df[num_cols] >= 0).all(axis=1)]
    df["year"] = df["year"].astype(int)
    df["quarter"] = df["quarter"].astype(int)
    df = df[df["quarter"].between(1, 4)]

    df["states"] = df["states"].map(clean_state)
    if "district" in df.columns:
        df["district"] = df["district"].map(clean_district)
    for col in ("trans_type", "brand"):
        if col in df.columns:
            df[col] = df[col].astype(str).str.strip()

    for col in num_cols:
        if col.endswith("counts"):
            df[col] = df[col].round().astype("int64")

    df["period"] = df["year"].astype(str) + " Q" + df["quarter"].astype(str)
    return df.sort_values(["year", "quarter", "states"]).reset_index(drop=True)


def main():
    parser = argparse.ArgumentParser(description="Clean PhonePe Pulse CSV files")
    parser.add_argument("--input", default="data", help="folder holding the raw CSV files")
    parser.add_argument("--output", default="cleaned_data", help="folder for cleaned CSV files")
    args = parser.parse_args()

    in_dir, out_dir = Path(args.input), Path(args.output)
    out_dir.mkdir(parents=True, exist_ok=True)

    missing = [n for n in FILES if not (in_dir / f"{n}.csv").exists()]
    if missing:
        sys.exit(f"Missing files in '{in_dir}': {', '.join(m + '.csv' for m in missing)}")

    for name, (key_cols, num_cols) in FILES.items():
        raw = pd.read_csv(in_dir / f"{name}.csv")
        cleaned = clean_file(raw, key_cols, num_cols)
        cleaned.to_csv(out_dir / f"{name}.csv", index=False)
        print(f"{name:24s} raw rows: {len(raw):6d} -> cleaned rows: {len(cleaned):6d}")

    print(f"\nDone. Cleaned files saved in '{out_dir}'.")


if __name__ == "__main__":
    main()
