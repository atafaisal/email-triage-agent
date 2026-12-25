import json

from llm_client import triage
from tools import create_ticket

OWNER_TEAMS = {
    "kyc_verification": "onboarding_support",
    "payment_issue": "payments_support",
    "api_integration": "developer_support",
    "account_access": "account_support",
    "product_question": "sales_support",
    "complaint": "customer_success",
    "other": "general_support",
}

EMAILS = [
    ("kyc_verification", "From: a@example.com\nSubject: PAN rejected\nMy PAN card scan keeps getting rejected during onboarding."),
    ("kyc_verification", "From: b@example.com\nSubject: Aadhaar mismatch\nVerification says my name does not match Aadhaar records."),
    ("kyc_verification", "From: c@example.com\nSubject: Video KYC stuck\nMy video KYC call disconnected twice and now shows pending."),
    ("payment_issue", "From: d@example.com\nSubject: Refund not received\nRefund was promised 10 days ago but money has not arrived."),
    ("payment_issue", "From: e@example.com\nSubject: Double debit\nMy account was debited twice for one transaction."),
    ("payment_issue", "From: f@example.com\nSubject: Settlement delayed\nYesterday's settlements have not reached our bank account."),
    ("api_integration", "From: g@partner.com\nSubject: API 500 errors\nYour verification API returns 500 for every request since morning."),
    ("api_integration", "From: h@partner.com\nSubject: Webhook signature failing\nWebhook signature verification fails in production but works in sandbox."),
    ("api_integration", "From: i@partner.com\nSubject: SDK crash on Android\nYour SDK crashes our app on Android 14 when opening the camera."),
    ("account_access", "From: j@example.com\nSubject: Locked out\nMy account got locked after three wrong password attempts."),
    ("account_access", "From: k@example.com\nSubject: OTP expired instantly\nOTP shows expired the moment I enter it."),
    ("account_access", "From: l@example.com\nSubject: Changed phone number\nI changed my mobile number and cannot log in anymore."),
    ("product_question", "From: m@company.com\nSubject: Pricing query\nWhat is your per-verification pricing above 1 lakh checks a month?"),
    ("product_question", "From: n@company.com\nSubject: Does it support passports\nCan your product verify international passports for NRI customers?"),
    ("product_question", "From: o@company.com\nSubject: Trial access\nHow do we get sandbox access to evaluate your APIs?"),
    ("complaint", "From: p@example.com\nSubject: Terrible support experience\nNobody replies to my emails for a week. This is unacceptable service."),
    ("complaint", "From: q@example.com\nSubject: Escalating to management\nYour team keeps closing my tickets without resolving anything."),
    ("other", "From: r@example.com\nSubject: Office address\nWhat is your registered office address for our vendor records?"),
    ("other", "From: s@example.com\nSubject: Partnership enquiry\nWe run a CA firm and want to explore a referral partnership."),
    ("kyc_verification", "From: t@example.com\nSubject: Urgent: loan blocked\nThis is my fourth email. PAN verification still failing and my loan disbursal is tomorrow. Fix this now."),
]

results = []
correct = 0
total_cost = 0

for expected, email in EMAILS:
    outcome = triage(email, provider="qwen")
    result = outcome["result"]
    ticket = create_ticket(
        category=result["category"],
        priority=result["priority"],
        summary=result["summary"],
        owner_team=OWNER_TEAMS[result["category"]],
    )
    ok = result["category"] == expected
    correct += ok
    total_cost += outcome["cost"] or 0
    results.append({"expected": expected, "ticket": ticket,
                    "input_tokens": outcome["input_tokens"],
                    "output_tokens": outcome["output_tokens"],
                    "cost": outcome["cost"]})
    print(f"{ticket['ticket_id']} expected={expected} got={result['category']} "
          f"priority={result['priority']} {'OK' if ok else 'WRONG'}")

with open("tickets.json", "w") as file:
    json.dump(results, file, indent=2)

print(f"\n{correct}/20 correct, total cost ${total_cost:.6f}, saved to tickets.json")