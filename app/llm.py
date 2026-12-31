"""SQL generators."""
import os
import re

from .context import build_prompt

EXAMPLES = {
    "how many customers are there in each city": "SELECT city, COUNT(*) AS customers FROM customers GROUP BY city ORDER BY customers DESC",
    "what is the total balance by account type": "SELECT account_type, ROUND(SUM(balance), 2) AS total_balance FROM accounts GROUP BY account_type",
    "who are the top 5 customers by balance": "SELECT c.name, ROUND(SUM(a.balance), 2) AS balance FROM customers c JOIN accounts a USING (customer_id) GROUP BY c.customer_id ORDER BY balance DESC LIMIT 5",
    "what is the total transaction amount by channel": "SELECT channel, ROUND(SUM(amount), 2) AS total FROM transactions GROUP BY channel ORDER BY total DESC",
    "show the monthly number of transactions": "SELECT strftime('%Y-%m', txn_date) AS month, COUNT(*) AS txns FROM transactions GROUP BY month ORDER BY month",
}


def normalise(q: str) -> str:
    return re.sub(r"[^a-z0-9 ]", "", q.lower()).strip()


class Demo:
    """No LLM: knows only the example questions, for offline demos."""
    name = "demo"

    def generate(self, question, error=None, history=(), temperature=0):
        return EXAMPLES.get(normalise(question), "CANNOT_ANSWER")


class HuggingFace:
    name = "huggingface"

    def __init__(self):
        from huggingface_hub import InferenceClient
        self.client = InferenceClient(token=os.getenv("HF_TOKEN"), timeout=60)
        self.model = os.getenv("LLM_MODEL", "openai/gpt-oss-120b")

    def generate(self, question, error=None, history=(), temperature=0):
        user = question if not error else f"{question}\nYour previous SQL failed: {error}\nFix it."
        out = self.client.chat_completion(
            [{"role": "system", "content": build_prompt(question, EXAMPLES, history)}, {"role": "user", "content": user}],
            model=self.model, max_tokens=1500, temperature=temperature)
        text = (out.choices[0].message.content or "").strip()
        return re.sub(r"^```(?:sql)?|```$", "", text).strip()


def build_llm():
    return HuggingFace() if os.getenv("LLM_PROVIDER") == "huggingface" else Demo()
