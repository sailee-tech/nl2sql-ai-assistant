import json

from app import service
from app.context import build_prompt, link_tables
from app.llm import EXAMPLES

from .test_app import Fake, db  # noqa: F401  (fixture)


def test_schema_linking_adds_join_bridge():
    assert link_tables("total spend by customer city") == ["accounts", "customers", "transactions"]
    assert "loans" not in build_prompt("balance by account type", EXAMPLES)


def test_glossary_and_history_reach_the_prompt():
    prompt = build_prompt("NPA loans", EXAMPLES, [{"question": "old q", "sql": "SELECT 1"}])
    assert "status = 'DEFAULT'" in prompt and "old q" in prompt


def test_majority_result_wins(db):
    llm = Fake("SELECT COUNT(*) FROM loans", "SELECT COUNT(*) FROM accounts",
               "SELECT COUNT(loan_id) FROM loans")
    r = service.consensus("x", llm, db, n=3)
    assert r["rows"] == [[80]] and r["agreement"] == 0.67


def test_audit_log_has_no_rows(tmp_path, monkeypatch):
    monkeypatch.setenv("AUDIT_LOG", str(tmp_path / "a.jsonl"))
    service.audit("q", {"status": "ok", "sql": "SELECT 1", "rows": [[1]]})
    assert "rows" not in json.loads((tmp_path / "a.jsonl").read_text())
