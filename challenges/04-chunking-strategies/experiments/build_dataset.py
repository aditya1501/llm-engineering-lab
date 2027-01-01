"""Build datasets/policies/v1.json: 4 fictional policy documents and 28 questions with their evidence.

`evidence` lists the strings that must appear together in ONE retrieved chunk for the
question to be answerable. "section" questions also need the heading, because the same
sentence pattern appears in several sections with different values.
"""

from __future__ import annotations

import json
from pathlib import Path

OUT = Path(__file__).resolve().parents[3] / "datasets" / "policies" / "v1.json"

DOCS = {
    "offices": """# Office guide

This guide covers the three offices of Sahyadri Labs. Ask the admin team if something here is out of date.

## Pune office

The Pune office is open from 8 am to 8 pm on weekdays. Parking costs Rs 30 a day and is paid at the gate. Lunch is served from 12.30 pm to 2 pm on the fourth floor. Visitors need a pass, which the host requests one day in advance.

## Kochi office

The Kochi office is open from 9 am to 7 pm on weekdays. Parking costs Rs 50 a day and is paid by UPI. Lunch is served from 1 pm to 2.30 pm in the courtyard. Visitors sign in at the front desk, and no advance request is needed.

## Jaipur office

The Jaipur office is open from 10 am to 6 pm on weekdays. Parking is free for employees and costs Rs 20 a day for guests. Lunch is not served, but the canteen next door gives a 15% discount with an ID card. Visitors need approval from the office manager.

## Lost ID cards

Report a lost ID card to security on the same day. A replacement costs Rs 250 and is ready in two working days. Until then, use a day pass from the front desk.""",
    "leave": """# Leave policy

Every employee gets paid leave from the first day of work. The leave year runs from April to March.

## Casual leave

Employees receive 8 days of casual leave a year. It cannot be carried forward. Apply at least one day before, except in an emergency. In an emergency, tell your manager by phone before 10 am and apply in the portal when you return.

## Sick leave

Employees receive 10 days of sick leave a year. Up to 5 unused days can be carried forward. A medical certificate is needed for absences longer than 2 days. Send the certificate to HR within a week of returning, or the days are counted as unpaid leave.

## Earned leave

Employees receive 15 days of earned leave a year. Up to 30 unused days can be carried forward. Apply at least two weeks before. Days above the carry-forward limit are paid out with the April salary.

## Parental leave

Mothers receive 26 weeks of paid leave. Fathers receive 4 weeks of paid leave, which can be split into two parts within the first year. Adoptive parents receive 12 weeks. Tell HR about the expected date at least eight weeks before, so that a replacement can be arranged.""",
    "expenses": """# Travel and expenses

Book travel through the portal. Bookings made elsewhere are refunded only with a manager's approval in writing.

## Domestic travel

The hotel limit is Rs 4,500 a night in metro cities and Rs 3,000 elsewhere. The meal allowance is Rs 1,200 a day. Economy class is used for all flights. Trains may be booked in AC 2-tier.

## International travel

The hotel limit is USD 140 a night. The meal allowance is USD 50 a day. Economy class is used for flights under 8 hours, and premium economy is allowed for longer ones. Travel insurance is bought by the company and covers medical care up to USD 100,000.

## Claims

Submit claims within 30 days of the trip. Receipts are needed for anything above Rs 500. Claims are paid with the next salary if they arrive before the 20th. A claim sent after 30 days needs the finance head's approval, and a claim sent after 90 days is not paid.

## Client meals

Client meals are limited to Rs 2,000 a person. Write the names of everyone who attended on the claim. Alcohol is never refunded, even when the client ordered it.""",
    "oncall": """# On-call handbook

One engineer is on call for each service at all times. A shift lasts one week and starts on Monday at 11 am.

## Severity 1

A severity 1 incident means customers cannot pay. Acknowledge the page within 5 minutes. Post an update every 30 minutes in the incident channel. The review is due within 3 working days.

## Severity 2

A severity 2 incident means a feature is broken but payments work. Acknowledge the page within 15 minutes. Post an update every 2 hours in the incident channel. The review is due within 10 working days.

## Severity 3

A severity 3 incident means a minor fault with a workaround. Acknowledge the page by the next working day. No updates are needed. No review is needed.

## Rollbacks

Roll back first and investigate later. Any on-call engineer may roll back without approval. Database migrations are the exception: call the database team before you undo one, because a rollback can delete new data.

## Pay

On-call engineers receive Rs 6,000 a week. Work on a page between 11 pm and 6 am earns half a day off, which must be taken within 30 days.""",
}

QUESTIONS = [
    # one sentence holds the whole answer
    ("fact", "offices", "How much does a replacement ID card cost?", ["A replacement costs Rs 250"]),
    ("fact", "offices", "What discount does the canteen give?", ["15% discount"]),
    ("fact", "leave", "How long is leave for adoptive parents?", ["Adoptive parents receive 12 weeks"]),
    ("fact", "leave", "When does the leave year run?", ["The leave year runs from April to March"]),
    ("fact", "expenses", "Is alcohol refunded?", ["Alcohol is never refunded"]),
    ("fact", "expenses", "What is the limit for client meals?", ["Client meals are limited to Rs 2,000 a person"]),
    ("fact", "expenses", "What does the travel insurance cover?", ["covers medical care up to USD 100,000"]),
    ("fact", "oncall", "How much are on-call engineers paid a week?", ["On-call engineers receive Rs 6,000 a week"]),
    ("fact", "oncall", "When does an on-call shift start?", ["starts on Monday at 11 am"]),
    # the answer needs two neighbouring sentences
    ("two_sentences", "offices", "What do I do until the new ID card is ready?", ["ready in two working days", "use a day pass"]),
    ("two_sentences", "leave", "What happens if I send the medical certificate late?", ["A medical certificate is needed", "counted as unpaid leave"]),
    ("two_sentences", "leave", "Casual leave in an emergency: whom do I tell and when do I apply?", ["by phone before 10 am", "apply in the portal when you return"]),
    ("two_sentences", "leave", "What happens to earned leave above the carry-forward limit?", ["Up to 30 unused days", "paid out with the April salary"]),
    ("two_sentences", "expenses", "When are claims paid and when are they refused?", ["before the 20th", "after 90 days is not paid"]),
    ("two_sentences", "oncall", "Can I roll back a database migration without approval?", ["may roll back without approval", "call the database team"]),
    ("two_sentences", "expenses", "What must a client meal claim contain?", ["Client meals are limited", "names of everyone who attended"]),
    # the sentence means nothing without its heading
    ("section", "offices", "How much is parking in the Kochi office?", ["Kochi office", "Parking costs Rs 50"]),
    ("section", "offices", "How much is parking in the Pune office?", ["Pune office", "Parking costs Rs 30"]),
    ("section", "offices", "When is lunch served in the Kochi office?", ["Kochi office", "1 pm to 2.30 pm"]),
    ("section", "offices", "Do visitors to the Jaipur office need approval?", ["Jaipur office", "approval from the office manager"]),
    ("section", "leave", "How many sick leave days can be carried forward?", ["sick leave", "Up to 5 unused days"]),
    ("section", "leave", "How early do I apply for earned leave?", ["earned leave", "at least two weeks before"]),
    ("section", "expenses", "What is the meal allowance for international travel?", ["International travel", "USD 50 a day"]),
    ("section", "expenses", "What is the meal allowance for domestic travel?", ["Domestic travel", "Rs 1,200 a day"]),
    ("section", "oncall", "How often are updates posted for severity 2?", ["severity 2", "every 2 hours"]),
    ("section", "oncall", "When is the review due for severity 1?", ["severity 1", "within 3 working days"]),
    ("section", "oncall", "When is the review due for severity 2?", ["severity 2", "within 10 working days"]),
    ("section", "oncall", "How fast do I acknowledge a severity 1 page?", ["severity 1", "within 5 minutes"]),
]


def main() -> None:
    data = {"version": "v1", "documents": DOCS,
            "questions": [{"type": t, "document": d, "text": q, "evidence": e} for t, d, q, e in QUESTIONS]}
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
