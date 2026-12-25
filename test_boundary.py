from llm_client import triage

CASES = [
    ("other", "From: r@example.com\nSubject: Office address\nWhat is your registered office address for our vendor records?"),
    ("other", "From: s@example.com\nSubject: Partnership enquiry\nWe run a CA firm and want to explore a referral partnership."),
    ("product_question", "From: m@company.com\nSubject: Pricing query\nWhat is your per-verification pricing above 1 lakh checks a month?"),
    ("product_question", "From: n@company.com\nSubject: Does it support passports\nCan your product verify international passports for NRI customers?"),
    ("product_question", "From: o@company.com\nSubject: Trial access\nHow do we get sandbox access to evaluate your APIs?"),
]

for expected, email in CASES:
    result = triage(email, provider="qwen")["result"]
    ok = result["category"] == expected
    print(f"expected={expected} got={result['category']} {'OK' if ok else 'WRONG'}")