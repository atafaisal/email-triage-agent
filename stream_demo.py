import os
import time

from anthropic import Anthropic
from dotenv import load_dotenv

load_dotenv()

client = Anthropic(
    api_key=os.environ["AIROUTER_API_KEY"],
    base_url="https://api.airouter.in",  # no /v1 for Claude models
)

start = time.perf_counter()
first_token_at = None
chunks = 0

with client.messages.stream(
    model="anthropic/claude-haiku-5.5",
    max_tokens=120,
    thinking={"type": "disabled"},
    output_config={"effort": "low"},
    system="You confirm support tickets in one short, friendly paragraph.",
    messages=[{
        "role": "user",
        "content": "Ticket TKT-1001 created: category kyc_verification, "
                   "priority high. Write the customer confirmation.",
    }],
) as stream:
    for text in stream.text_stream:
        if first_token_at is None:
            first_token_at = time.perf_counter()
        chunks += 1
        print(text, end="", flush=True)
    final = stream.get_final_message()

total = time.perf_counter() - start
print("\n---")
print(f"chunks received : {chunks}")
if first_token_at is not None:
    print(f"time to 1st token: {first_token_at - start:.2f}s")
print(f"total time       : {total:.2f}s")
print(f"stop_reason      : {final.stop_reason}")
print(f"usage            : {final.usage}")