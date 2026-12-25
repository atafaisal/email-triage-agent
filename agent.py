import json
import os

from anthropic import Anthropic
from dotenv import load_dotenv

from llm_client import CATEGORIES
from tools import create_ticket, check_existing_tickets

load_dotenv()

client = Anthropic(
    api_key=os.getenv("AIROUTER_API_KEY"),
    base_url="https://api.airouter.in",
)

TOOLS = [
    {
        "name": "check_existing_tickets",
        "description": "Check if the customer already has an open ticket",
        "input_schema": {
            "type": "object",
            "properties": {
                "customer_email": {"type": "string", "description": "Customer's email address"},
            },
            "required": ["customer_email"],
        }
    },
    {
        "name": "create_ticket",
        "description": "Create a new support ticket for the customer",
        "input_schema": {
            "type": "object",
            "properties": {
                "category": {"type": "string", "enum": CATEGORIES, "description": "Category of the issue"},
                "priority": {"type": "string", "enum": ["low", "medium", "high"], "description": "Priority of the ticket"},
                "summary": {"type": "string", "description": "Brief summary of the issue"},
                "owner_team": {"type": "string", "description": "Team responsible for handling the ticket"},
            },
            "required": ["category", "priority", "summary", "owner_team"],
        },
    },   
]

TOOL_FUCTIONS = {
    "check_existing_tickets": check_existing_tickets,
    "create_ticket": create_ticket,
}

SYSTEM = """You are an email triage agent. For each email:
1. Call check_existing_tickets with the sender's email address.
2. Call create_ticket with the correct category, priority, summary and owner team.
3. Reply with one sentence confirming the ticket ID and whether the customer already had an open ticket.
Category must be exactly one of the enum values. Anger raises priority, it does not change category."""

def run_agent(email):
    messages = [{ "role": "user", "content": email }]

    for step in range(5):
        response = client.messages.create(
            model="anthropic/claude-haiku-5.5",
            max_tokens=500,
            thinking={"type":"disabled"},  
            output_config={"effort": "low"},
            system=SYSTEM,
            tools=TOOLS,
            messages=messages,
        )
        print(
            f"step {step}: stop_reason={response.stop_reason} "
            f"in={response.usage.input_tokens} out={response.usage.output_tokens}"
        )

        if response.stop_reason != "tool_use":
            text = "".join(b.text for b in response.content if b.type == "text")
            return text

        messages.append({"role": "assistant", "content": response.content})

        tool_result = []
        for block in response.content:
            if block.type == "tool_use":
                print(f"Claude wants: {block.name}({block.input})")
                result = TOOL_FUCTIONS[block.name](**block.input)
                print(f"Tool returned: {result}")
                tool_result.append({
                    "type": "tool_result",
                    "tool_use_id": block.id,
                    "content": json.dumps(result),
                })

        messages.append({"role": "user", "content": tool_result})

    return "Stopped: too many steps"

if __name__ == "__main__":
    email = """From: priya@example.com
Subject: PAN verification failing again
Hi team, I have tried verifying my PAN three times since yesterday
and it keeps failing during onboarding. My loan application is stuck.
Please help urgently."""
    print(run_agent(email))
