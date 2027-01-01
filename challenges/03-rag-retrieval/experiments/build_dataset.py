"""Build datasets/help_centre/v1.json: 36 fictional help passages and 40 questions."""

from __future__ import annotations

import json
from pathlib import Path

OUT = Path(__file__).resolve().parents[3] / "datasets" / "help_centre" / "v1.json"

PASSAGES = {
    "upi-limit": "Verified customers can send up to Rs 1,00,000 a day by UPI.",
    "upi-limit-new": "New customers can send up to Rs 5,000 a day by UPI during the first 24 hours after registration.",
    "refund-card": "Refunds to a debit or credit card take 5 to 7 working days.",
    "refund-wallet": "Refunds to the Nimbus wallet arrive within 30 minutes.",
    "np-101": "Error NP-101 means the bank server did not respond. Wait ten minutes and try again.",
    "np-110": "Error NP-110 means the UPI PIN was entered wrongly three times. The PIN stays locked for 24 hours.",
    "np-201": "Error NP-201 means the merchant account is closed. Your money is returned automatically.",
    "np-210": "Error NP-210 means the daily transfer limit was reached. The limit resets at midnight.",
    "card-block": "To block a card, open Cards, choose the card and tap Block. It stops working immediately.",
    "card-unblock": "To unblock a card, open Cards, tap Unblock and confirm with your UPI PIN.",
    "phone-lost": "If your handset is stolen, call 1800-000-111 to freeze the account until you sign in on a new device.",
    "mobile-change": "To change the registered mobile number, visit a branch with your Aadhaar and the new SIM.",
    "email-change": "To change your email address, open Profile, tap Email and confirm the code we send.",
    "kyc-docs": "For KYC, upload your PAN and one address proof such as Aadhaar, passport or voter ID.",
    "kyc-rejected": "KYC is rejected when the photo is blurred or the name differs from your PAN. Upload it again.",
    "account-close": "To close your account, empty the wallet and submit the closure form. It takes 3 working days.",
    "account-reopen": "A closed account can be reopened within 90 days by contacting support.",
    "statement": "Download a monthly statement from Profile, Statements. It is a password-protected PDF.",
    "tax-certificate": "The annual interest certificate for income tax filing is available from 15 April.",
    "gold-buy": "Digital gold purchases start at Rs 10 and are stored in an insured vault.",
    "gold-sell": "You can sell digital gold 48 hours after buying it. The money reaches your bank the next day.",
    "gold-delivery": "Gold coins are delivered to your home for holdings of 1 gram or more. Making charges apply.",
    "cashback-expiry": "Cashback expires 60 days after it is credited.",
    "referral": "You earn Rs 100 when a friend you invite makes a first payment.",
    "autopay-start": "To start AutoPay, open a bill, tap AutoPay and set a maximum amount.",
    "autopay-stop": "To stop AutoPay, open Mandates and tap Cancel at least one day before the due date.",
    "debited-failed": "If money was deducted but the payment failed, it is reversed within 3 working days.",
    "wrong-person": "If you paid the wrong person, ask the receiver to return it. We cannot reverse a completed transfer.",
    "support-hours": "Chat support is open all day. Phone support is open from 9 am to 9 pm.",
    "language": "The app is available in Hindi, Tamil, Kannada, Bengali, Marathi and English.",
    "settlement": "Shop owners receive the day's collections in their bank by 9 am the next morning.",
    "merchant-fee": "Merchants pay 1.8% on credit card payments and nothing on UPI payments.",
    "qr-replace": "Order a new QR sticker from the Business tab. It is free and arrives in 4 days.",
    "abroad": "International payments work in the UAE, Singapore and Nepal once you turn on Global UPI.",
    "emi-late": "A late EMI costs Rs 500 plus 2% interest a month on the overdue amount.",
    "emi-prepay": "You can repay a loan early after 6 instalments without a penalty.",
}

QUESTIONS = {
    # the question contains the exact code or term
    "exact": [
        ("What is error NP-101?", "np-101"), ("NP-110 meaning", "np-110"), ("I got NP-201 at a shop", "np-201"),
        ("Why do I see NP-210?", "np-210"), ("Global UPI countries", "abroad"), ("AutoPay maximum amount", "autopay-start"),
        ("PAN for KYC", "kyc-docs"), ("QR sticker order", "qr-replace"), ("monthly statement PDF", "statement"),
        ("digital gold minimum purchase Rs 10", "gold-buy"),
    ],
    # same meaning, few shared words
    "paraphrase": [
        ("Someone took my phone, how do I secure my money?", "phone-lost"), ("Does my reward money run out?", "cashback-expiry"),
        ("I transferred cash to a stranger by mistake", "wrong-person"), ("Can I use the app while travelling overseas?", "abroad"),
        ("When do shopkeepers get paid?", "settlement"), ("What do I get for inviting people?", "referral"),
        ("Penalty for missing an instalment", "emi-late"), ("My balance went down but the order did not go through", "debited-failed"),
        ("Is there someone I can call at night?", "support-hours"), ("Document for filing returns with the income tax office", "tax-certificate"),
    ],
    # misspelled, as people type on a phone
    "typo": [
        ("cashbck expiery", "cashback-expiry"), ("how to unblok crad", "card-unblock"), ("refnd to walet", "refund-wallet"),
        ("chnage emial", "email-change"), ("downlod statment", "statement"), ("delivry of gold cions", "gold-delivery"),
        ("cancle autpay mandat", "autopay-stop"), ("kyc rejectd blured foto", "kyc-rejected"), ("reopn closd acount", "account-reopen"),
        ("merchnt fee credt card", "merchant-fee"),
    ],
    # another passage is nearly the same
    "lookalike": [
        ("UPI limit for a new customer", "upi-limit-new"), ("UPI limit for a verified customer", "upi-limit"),
        ("How long does a refund to a credit card take?", "refund-card"), ("How long does a wallet refund take?", "refund-wallet"),
        ("How do I block a card?", "card-block"), ("How do I unblock a card?", "card-unblock"),
        ("Start AutoPay on a bill", "autopay-start"), ("Stop AutoPay before the due date", "autopay-stop"),
        ("How soon can I sell gold after buying?", "gold-sell"), ("Close my account", "account-close"),
    ],
}


def main() -> None:
    data = {"version": "v1", "passages": [{"id": k, "text": v} for k, v in PASSAGES.items()],
            "questions": [{"type": kind, "text": q, "answer_id": a} for kind, qs in QUESTIONS.items() for q, a in qs]}
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
