import itertools

_ticket_counter = itertools.count(1001)
_created_tickets = []


def create_ticket(category, priority, summary, owner_team):
    ticket = {
        "ticket_id": f"TKT-{next(_ticket_counter)}",
        "category": category,
        "priority": priority,
        "summary": summary,
        "owner_team": owner_team,
        "status": "open",
    }
    _created_tickets.append(ticket)
    return ticket


def check_existing_tickets(customer_email):
    # Mock lookup: pretend this customer already has one open ticket
    if customer_email.endswith("@example.com"):
        return [{"ticket_id": "TKT-1000", "status": "open",
                 "summary": "Earlier onboarding issue"}]
    return []

if __name__ == "__main__":
    print(create_ticket("kyc_verification", "high", "PAN failing", "onboarding_support"))
    print(create_ticket("payment_issue", "medium", "Duplicate charge", "payments_support"))
    print(check_existing_tickets("priya@example.com"))
    print(check_existing_tickets("someone@realmail.in"))