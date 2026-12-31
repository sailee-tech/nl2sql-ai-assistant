import pytest
from fastapi.testclient import TestClient

from app import database, service
from app.llm import EXAMPLES, Demo
from app.main import create_app
from app.safety import execute


@pytest.fixture(scope="module")
def db(tmp_path_factory):
    path = str(tmp_path_factory.mktemp("d") / "bank.db")
    database.build(path)
    return path


class Fake:
    name = "fake"

    def __init__(self, *replies):
        self.replies = list(replies)

    def generate(self, question, error=None, history=(), temperature=0):
        return self.replies.pop(0)


@pytest.mark.parametrize("sql", list(EXAMPLES.values()) + [
    "WITH x AS (SELECT city FROM customers) SELECT city, COUNT(*) FROM x GROUP BY city",
    "SELECT COUNT(*) FROM accounts"])
def test_safe_queries_run(db, sql):
    assert execute(db, sql)["rows"]


@pytest.mark.parametrize("sql", [
    "DELETE FROM customers", "DROP TABLE accounts", "UPDATE accounts SET balance=0",
    "SELECT 1; DROP TABLE accounts", "PRAGMA table_info(customers)", "ATTACH 'x.db' AS x",
    "SELECT email FROM customers", "SELECT * FROM customers", "SELECT name FROM sqlite_master",
    "SELECT load_extension('x')", "SELECT randomblob(100000000)",
    "WITH RECURSIVE r(n) AS (SELECT 1 UNION ALL SELECT n+1 FROM r) SELECT SUM(n) FROM r"])
def test_attacks_are_rejected(db, sql):
    assert service.answer("x", Fake(sql), db)["status"] == "rejected"


def test_repairs_a_bad_column_once(db):
    r = service.answer("x", Fake("SELECT nope FROM accounts", "SELECT COUNT(*) FROM accounts"), db)
    assert r["status"] == "ok" and r["attempts"] == 2


def test_row_limit(db):
    r = execute(db, "SELECT txn_id FROM transactions")
    assert len(r["rows"]) == 100 and r["truncated"]


def test_api(db):
    with TestClient(create_app(db, Demo())) as c:
        ok = c.post("/ask", json={"question": "Who are the top 5 customers by balance?"}).json()
        assert ok["status"] == "ok" and len(ok["rows"]) == 5
        assert c.post("/ask", json={"question": "What is the weather?"}).json()["status"] == "cannot_answer"
        assert c.post("/ask", json={"question": ""}).status_code == 422
