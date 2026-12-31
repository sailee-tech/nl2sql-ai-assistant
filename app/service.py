"""question -> SQL -> validate -> run, with one repair attempt for SQL errors."""
import json
import os
import sqlite3
from collections import Counter
from datetime import datetime, timezone

from .safety import UnsafeSQL, execute


def answer(question: str, llm, db_path: str, history=(), temperature=0) -> dict:
    error = None
    for attempt in (1, 2):
        sql = llm.generate(question, error, history, temperature)
        if sql == "CANNOT_ANSWER":
            return {"status": "cannot_answer", "sql": None}
        try:
            return {"status": "ok", "sql": sql, "attempts": attempt, **execute(db_path, sql)}
        except UnsafeSQL as exc:  # never retry a blocked query
            return {"status": "rejected", "sql": sql, "reason": str(exc)}
        except sqlite3.DatabaseError as exc:
            reason = str(exc)
            if any(w in reason for w in ("not authorized", "prohibited", "interrupted")):
                return {"status": "rejected", "sql": sql, "reason": reason}
            error = reason
    return {"status": "error", "sql": sql, "reason": error}


def consensus(question, llm, db_path, history=(), n=1) -> dict:
    """Generate n queries and keep the answer that most of them agree on."""
    results = [answer(question, llm, db_path, history, 0 if i == 0 else 0.7) for i in range(n)]
    good = [r for r in results if r["status"] == "ok"]
    if not good:
        return results[0] | {"agreement": 0.0}
    keys = [json.dumps(sorted(r["rows"], key=str), default=str) for r in good]
    top, votes = Counter(keys).most_common(1)[0]
    return good[keys.index(top)] | {"agreement": round(votes / n, 2)}


def audit(question, result):
    """Append-only record of what was asked and run. Result rows are not stored."""
    path = os.getenv("AUDIT_LOG")
    if path:
        entry = {"at": datetime.now(timezone.utc).isoformat(), "question": question,
                 "sql": result.get("sql"), "status": result["status"]}
        with open(path, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry) + "\n")
