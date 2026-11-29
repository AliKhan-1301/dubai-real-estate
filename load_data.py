"""Load the Dubai Land Department transactions export (two CSV parts) and cache the English columns.

Download "Real Estate Transactions" as CSV from https://data.dubai/en/l/470061 (free account needed),
put the transactions_*.csv parts in data/raw/, then run:  python load_data.py
"""
import glob

import pandas as pd

COLS = ["transaction_id", "instance_date", "trans_group_en", "procedure_name_en", "reg_type_en", "property_type_en",
        "property_sub_type_en", "property_usage_en", "area_name_en", "master_project_en", "project_name_en", "rooms_en",
        "has_parking", "procedure_area", "actual_worth", "meter_sale_price", "nearest_metro_en", "nearest_mall_en",
        "nearest_landmark_en"]

files = sorted(glob.glob("data/raw/transactions_*.csv"))
assert files, "put the DLD transactions_*.csv parts in data/raw/"
df = pd.concat((pd.read_csv(f, usecols=COLS, dtype=str) for f in files), ignore_index=True)
assert df.transaction_id.is_unique, "transaction IDs repeat across parts"
df.to_pickle("data/transactions.pkl")
print(f"{len(df):,} transactions from {len(files)} files -> data/transactions.pkl")
