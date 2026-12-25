import json
import os

from anthropic import Anthropic
from dotenv import load_dotenv
from openai import OpenAI
from retry import with_retry

load_dotenv()

CATEGORIES = [
    "kyc_verification",
    "payment_issue",
    "api_integration",
    "account_access",
    "product_question",
    "complaint",
    "other",
]

PRIORITIES = ["low", "medium", "high"]

SYSTEM = """You triage support emails. Reply with only JSON:
{"category": ..., "priority": "low|medium|high", "summary": ...}

category must be exactly one of these values, lowercase with underscores:
- kyc_verification: PAN/Aadhaar/identity checks, onboarding verification failures
- payment_issue: failed, duplicate or stuck payments, refunds, settlement delays
- api_integration: API/SDK errors, webhooks, auth tokens, sandbox vs production
- account_access: login, password, OTP, locked account
- product_question is ONLY about the product itself. Questions about the
company (office address, partnerships, vendor or admin matters) are other.
Examples: "What is your office address?" is other.
"We want to discuss a partnership" is other.
"Do you support passport verification?" is product_question."Can we get sandbox access to try the APIs?" is product_question, not
api_integration. api_integration is only for an existing integration that
is broken or being built.
- complaint: dissatisfaction or escalation witßh no specific technical fault
- other: genuinely none of the above

Rules:
- If an email reports a specific fault, use that fault's category even if the tone is angry; anger raises priority, it does not change category.
- summary: one or two sentences, maximum 300 characters.
- No text outside the JSON."""

qwen = OpenAI(
    api_key=os.getenv("AIROUTER_API_KEY"),
    base_url="https://api.airouter.in/v1",
)

claude = Anthropic(
    api_key=os.getenv("AIROUTER_API_KEY"),
    base_url="https://api.airouter.in",
)


def parse_json(text):
    text = text.strip().removeprefix("```json").removesuffix("```").strip()
    return json.loads(text)


def triage_qwen(email):
    response = qwen.chat.completions.create(
    model="alibaba/qwen3.7-flash",
    max_tokens=200,
    temperature=0,
    reasoning_effort="none",
    messages=[
        {"role": "system", "content": SYSTEM + " /no_think"},
        {"role": "user", "content": email},
    ],
    )
    return {
        "result": validate_result(parse_json(response.choices[0].message.content)),
        "input_tokens": response.usage.prompt_tokens,
        "output_tokens": response.usage.completion_tokens,
        "cost": getattr(response.usage, "total_cost", None),
    }


def triage_claude(email):
    response = claude.messages.create(
        model="anthropic/claude-haiku-5.5",
        max_tokens=200,
        thinking={"type": "disabled"},
        output_config={"effort": "low"},
        system=SYSTEM,
        messages=[{"role": "user", "content": email}],
    )
    text = "".join(b.text for b in response.content if b.type == "text")
    return {
        "result": validate_result(parse_json(text)),
        "input_tokens": response.usage.input_tokens,
        "output_tokens": response.usage.output_tokens,
        "cost": getattr(response.usage, "total_cost", None),
    }


def triage(email, provider="qwen"):
    if provider == "qwen":
        call = triage_qwen
    elif provider == "claude":
        call = triage_claude
    else:
        raise ValueError(f"Unknown provider: {provider}")

    try:
        return with_retry(call, email)
    except ValueError as error:
        print(f"Invalid result ({error}); retrying once...")
        correction = (
            f"{email}\n\n"
            f"Your previous response was invalid: {error}. Please respond with valid JSON only, following the rules in the system prompt."
            ) 
        return with_retry(call, correction)

def validate_result(result):
    # 1. Must be a dict not a list or string
    if not isinstance(result, dict):
        raise ValueError(f"Result must be a JSON object, got {type(result).__name__}")

    # 2. Must have exactly 3 keys
    expected_keys = {"category", "priority", "summary"}
    if set(result.keys()) != expected_keys:
        raise ValueError(
            f"Result must have keys: {sorted(expected_keys)},"
            f"got {sorted(result.keys())}"
            )

    # 3. category must be og one of our 7 allowed values
    if result["category"] not in CATEGORIES:
        raise ValueError(
            f"Invalid category: {result['category']}. Must be one of {CATEGORIES}"
        )

    # 4. priority must be one of low, medium, high
    if result["priority"] not in PRIORITIES:
        raise ValueError(
            f"Invalid priority: {result['priority']}. Must be one of {PRIORITIES}"
        )   

    # 5. summary must be a string of max 300 characters
    summary = result["summary"]
    if not isinstance(summary, str) or not summary.strip():
        raise ValueError("Summary must be a non-empty string")
    if len(summary) > 300:
        raise ValueError(f"Summary must be at most 300 characters, got {len(summary)}")

    return result


# Sample usage for testing

if __name__ == "__main__":
    email = """Subject: PAN verification failing again
Hi team, I have tried verifying my PAN three times since yesterday
and it keeps failing during onboarding. My loan application is stuck.
Please help urgently."""
    print(triage(email, provider="claude"))

# if __name__ == "__main__":
#     tests = [
#         {"category": "kyc_verification", "priority": "high", "summary": "PAN failing."},
#         {"category": "Technical Issue", "priority": "high", "summary": "PAN failing."},
#         {"category": "kyc_verification", "priority": "urgent", "summary": "PAN failing."},
#         {"category": "kyc_verification", "priority": "high", "summary": ""},
#         {"category": "kyc_verification", "priority": "high"},
#         {"category": "kyc_verification", "priority": "high", "summary": "x", "extra": 1},
#     ]
#     for test in tests:
#         try:
#             validate_result(test)
#             print("PASS:", test)
#         except ValueError as error:
#             print("REJECTED:", error)

# if __name__ == "__main__":
#     emails = [
#         ("kyc_verification", "Subject: Aadhaar OTP verified but KYC still pending\nMy Aadhaar verification succeeded yesterday but my account still shows KYC pending and I cannot complete onboarding."),
#         ("payment_issue", "Subject: Charged twice for same order\nI was charged twice for order 4521 this morning. Please refund the duplicate payment."),
#         ("api_integration", "Subject: Webhook returning 401\nOur production webhook endpoint started returning 401 errors after we rotated our API key. Sandbox works fine."),
#         ("account_access", "Subject: OTP not arriving\nI am trying to log in but the OTP never arrives on my phone. I have tried four times."),
#         ("product_question", "Subject: Pricing for bulk verification\nWe expect 50,000 verifications a month. What pricing tier would apply to us?"),
#     ]

#     correct = 0
#     total_cost = 0
#     for expected, email in emails:
#         outcome = triage(email, provider="qwen")
#         got = outcome["result"]["category"]
#         ok = got == expected
#         correct += ok
#         total_cost += outcome["cost"] or 0
#         print(f"expected={expected} got={got} priority={outcome['result']['priority']} "
#               f"out_tokens={outcome['output_tokens']} {'OK' if ok else 'WRONG'}")

#     print(f"\n{correct}/5 correct, total cost ${total_cost:.6f}")