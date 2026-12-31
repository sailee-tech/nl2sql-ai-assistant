"""Writes the demo data and example outputs: python -m eval.export_samples"""
import csv
import json
import sqlite3
import tempfile
from pathlib import Path

from app import database, service
from app.llm import EXAMPLES, Demo

out = Path("sample_data")
out.mkdir(exist_ok=True)
db = tempfile.mkdtemp() + "/bank.db"
database.build(db)
con = sqlite3.connect(db)
for table in ["customers", "accounts", "transactions", "branches", "loans"]:
    cur = con.execute(f"SELECT * FROM {table}")
    with open(out / f"{table}.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow([d[0] for d in cur.description])
        w.writerows(cur)
con.close()
results = []
for question in EXAMPLES:
    r = service.answer(question, Demo(), db)
    results.append({"question": question, "sql": r["sql"], "columns": r["columns"], "rows": r["rows"][:5]})
(out / "example_outputs.json").write_text(json.dumps(results, indent=2))
