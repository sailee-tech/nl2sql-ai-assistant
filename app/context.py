"""Builds a focused prompt: only relevant tables, business terms and similar examples."""
import re

TABLES = {
    "customers": ("customers(customer_id, name, city)", "customer client city name people"),
    "accounts": ("accounts(account_id, customer_id->customers, account_type['SAVINGS','CURRENT'], balance, opened_on 'YYYY-MM-DD')",
                 "account balance savings current deposit opened"),
    "transactions": ("transactions(txn_id, account_id->accounts, txn_date 'YYYY-MM-DD', amount, txn_type['DEBIT','CREDIT'], channel['UPI','NEFT','CARD','ATM'])",
                     "transaction txn payment spend debit credit upi neft card atm channel inflow outflow"),
    "branches": ("branches(branch_id, city, region['North','South','West'])", "branch region"),
    "loans": ("loans(loan_id, customer_id->customers, branch_id->branches, loan_type['HOME','AUTO','PERSONAL'], principal, status['ACTIVE','CLOSED','DEFAULT'])",
              "loan lending borrower principal default npa exposure"),
}
# Tables needed to join two selected tables together
BRIDGES = {("customers", "transactions"): "accounts", ("branches", "customers"): "loans"}
GLOSSARY = {"npa": "NPA or bad loan means loans.status = 'DEFAULT'.",
            "exposure": "Exposure means SUM(principal) of ACTIVE loans.",
            "inflow": "Inflow means CREDIT transactions.",
            "outflow": "Outflow means DEBIT transactions.",
            "spend": "Spend means DEBIT transactions."}


def words(text):
    return {w.rstrip("s") for w in re.findall(r"[a-z]+", text.lower())}


def link_tables(question):
    q = words(question)
    chosen = {name for name, (_, keys) in TABLES.items() if q & words(keys)}
    for pair, bridge in BRIDGES.items():
        if set(pair) <= chosen:
            chosen.add(bridge)
    return sorted(chosen) or sorted(TABLES)  # unsure: send everything


def similar_examples(question, examples, k=3):
    q = words(question)

    def score(item):
        other = words(item[0])
        return len(q & other) / len(q | other)

    return [e for e in sorted(examples.items(), key=score, reverse=True)[:k] if score(e) > 0]


def build_prompt(question, examples, history=()):
    schema = "\n".join(TABLES[t][0] for t in link_tables(question))
    terms = " ".join(v for k, v in GLOSSARY.items() if k in words(question))
    shots = "\n".join(f"Q: {q}\nSQL: {s}" for q, s in similar_examples(question, examples))
    past = "\n".join(f"Q: {h['question']}\nSQL: {h['sql']}" for h in history[-3:])
    return (f"You write SQLite. Schema:\n{schema}\n{terms}\nExamples:\n{shots}\n"
            f"Earlier turns (for follow-up questions):\n{past}\n"
            "Return one SELECT statement only. Amounts are in INR. "
            "If the schema cannot answer, return exactly: CANNOT_ANSWER")
