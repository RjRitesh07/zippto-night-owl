"""Run from the project folder:  python run.py"""
import os
from pathlib import Path
import duckdb

root = Path(__file__).parent
os.chdir(root / "data")          # the SQL reads the CSVs from here
con = duckdb.connect()

for name in ["01_cleaning.sql", "02_questions.sql"]:
    print(f"\n===== {name} =====")
    for st in con.extract_statements((root / name).read_text(encoding="utf-8")):
        result = con.execute(st)
        if st.type == duckdb.StatementType.SELECT:
            label = [l for l in st.query.splitlines() if l.startswith("-- Q")]
            if label:
                print("\n" + label[-1][3:])
            print(result.df().to_string(index=False))
