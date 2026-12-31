"""Execution accuracy: does the model's SQL return the same rows as the reference SQL?
Run: LLM_PROVIDER=huggingface HF_TOKEN=... python -m eval.evaluate"""
from app import database, service
from app.llm import build_llm
from app.safety import execute

CASES = {
    "What is our loan exposure by region?": "SELECT b.region, SUM(l.principal) FROM loans l JOIN branches b USING (branch_id) WHERE l.status='ACTIVE' GROUP BY b.region",
    "How many NPA loans are there by loan type?": "SELECT loan_type, COUNT(*) FROM loans WHERE status='DEFAULT' GROUP BY loan_type",
    "What is the total spend of customers from Pune?": "SELECT SUM(t.amount) FROM transactions t JOIN accounts a USING (account_id) JOIN customers c USING (customer_id) WHERE c.city='Pune' AND t.txn_type='DEBIT'",
    "How many accounts are savings accounts?": "SELECT COUNT(*) FROM accounts WHERE account_type='SAVINGS'",
    "Which city has the most customers?": "SELECT city FROM customers GROUP BY city ORDER BY COUNT(*) DESC LIMIT 1",
    "What is the largest single transaction amount?": "SELECT MAX(amount) FROM transactions",
    "How many UPI transactions were debits?": "SELECT COUNT(*) FROM transactions WHERE channel='UPI' AND txn_type='DEBIT'",
    "What is the average balance of current accounts?": "SELECT AVG(balance) FROM accounts WHERE account_type='CURRENT'",
    "How many customers have more than one account?": "SELECT COUNT(*) FROM (SELECT customer_id FROM accounts GROUP BY customer_id HAVING COUNT(*)>1)",
}


def normal(rows):
    return sorted([[round(v, 2) if isinstance(v, float) else v for v in r] for r in rows], key=str)


if __name__ == "__main__":
    database.build("data/bank.db")
    llm, passed = build_llm(), 0
    for question, gold in CASES.items():
        got = service.answer(question, llm, "data/bank.db")
        ok = got["status"] == "ok" and normal(got["rows"]) == normal(execute("data/bank.db", gold)["rows"])
        passed += ok
        print("PASS" if ok else "FAIL", question)
    print(f"Execution accuracy ({llm.name}): {passed}/{len(CASES)}")
