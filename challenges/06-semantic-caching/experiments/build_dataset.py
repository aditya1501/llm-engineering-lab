"""Build datasets/cache_stream/v1.json: 24 topics, each with questions that share an answer and near misses that do not."""

from __future__ import annotations

import json
from pathlib import Path

OUT = Path(__file__).resolve().parents[3] / "datasets" / "cache_stream" / "v1.json"

# (first question, [same answer], [looks similar, different answer])
TOPICS = [
    ("How do I block my card?", ["How can I block my card?", "I want to block my card"], ["How do I unblock my card?"]),
    ("How do I start AutoPay?", ["How can I start AutoPay?", "how do i start autopay"], ["How do I stop AutoPay?"]),
    ("What is the UPI limit for 1 day?", ["What's the UPI limit for 1 day?", "UPI limit for 1 day"], ["What is the UPI limit for 7 days?"]),
    ("How long does a credit card refund take?", ["How long will a credit card refund take?", "credit card refund time"], ["How long does a debit card refund take?"]),
    ("How do I open a savings account?", ["How can I open a savings account?", "open a savings account"], ["How do I close a savings account?"]),
    ("How do I buy digital gold?", ["How can I buy digital gold?", "I want to buy digital gold"], ["How do I sell digital gold?"]),
    ("Can I travel with this pass?", ["Can I travel using this pass?", "can i travel with this pass"], ["Can I travel without this pass?"]),
    ("What is the fee for 3 EMIs?", ["What's the fee for 3 EMIs?", "fee for 3 EMIs"], ["What is the fee for 9 EMIs?"]),
    ("How do I change my email address?", ["How can I change my email address?", "change my email address"], ["How do I change my home address?"]),
    ("When does the Pune branch open?", ["When does the Pune branch open today?", "Pune branch opening time"], ["When does the Kochi branch open?"]),
    ("How do I add a nominee?", ["How can I add a nominee?", "add a nominee"], ["How do I remove a nominee?"]),
    ("Is there a charge for cash withdrawal?", ["Is there any charge for cash withdrawal?", "cash withdrawal charge"], ["Is there a charge for cash deposit?"]),
    ("How do I enable international payments?", ["How can I enable international payments?", "enable international payments"], ["How do I disable international payments?"]),
    ("What documents are needed for a home loan?", ["Which documents are needed for a home loan?", "home loan documents needed"], ["What documents are needed for a car loan?"]),
    ("How do I increase my card limit?", ["How can I increase my card limit?", "increase my card limit"], ["How do I decrease my card limit?"]),
    ("What is the interest rate for 12 months?", ["What's the interest rate for 12 months?", "interest rate for 12 months"], ["What is the interest rate for 24 months?"]),
    ("How do I send money abroad?", ["How can I send money abroad?", "send money abroad"], ["How do I receive money abroad?"]),
    ("Can I cancel before the due date?", ["Could I cancel before the due date?", "cancel before the due date"], ["Can I cancel after the due date?"]),
    ("Where is my tax certificate?", ["Where can I find my tax certificate?", "tax certificate"], ["Where is my KYC certificate?"]),
    ("How do I reset my UPI PIN?", ["How can I reset my UPI PIN?", "reset my UPI PIN"], ["How do I reset my app password?"]),
    ("Why was my KYC rejected?", ["Why did my KYC get rejected?", "KYC rejected why"], ["Why was my loan rejected?"]),
    ("How do I download a statement for 2025?", ["How can I download a statement for 2025?", "download statement for 2025"], ["How do I download a statement for 2024?"]),
    ("Does cashback expire?", ["Does my cashback expire?", "cashback expire"], ["Does my card expire?"]),
    ("How do I report a wrong transfer?", ["How can I report a wrong transfer?", "report wrong transfer"], ["How do I report a lost card?"]),
]


def main() -> None:
    rows = []
    for i, (first, same, different) in enumerate(TOPICS):
        split = "dev" if i % 2 == 0 else "test"
        # the near miss arrives while the first question is cached, which is when it can do harm
        stream = [(first, "main"), (different[0], "near_miss"), (same[0], "main"), (same[1], "main"), (first, "main")]
        rows += [{"split": split, "topic": i, "question": q, "answer": f"topic {i} {kind}"} for q, kind in stream]
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps({"version": "v1", "stream": rows}, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
