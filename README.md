# Email Triage Agent

A support-email triage system built to explore a production question: where does an agent loop actually earn its cost, and where is a single cheap classification call enough?

Synthetic data only. Tools are mocked. Claude is accessed via the AIRouter gateway (Anthropic-compatible Messages API); the code is portable to a direct Anthropic account by changing the base URL, key and model slug.

## Design: tiered, agent loop as the exception

Implemented today is Tier 1 plus a standalone Tier 2 loop; Tier 0 and the
automatic escalation trigger are the design this is building toward, not yet code.

- **Tier 0 — deterministic code, zero tokens (design, not yet implemented):** exact-duplicate hashing, same-thread/customer ticket appending, rule routing for known senders.
- **Tier 1 — single-call classification (implemented):** one Qwen call per new email returns validated JSON (`category`, `priority`, `summary`); code routes to an owner team by rule. Handles the bulk of volume at fixed cost.
- **Tier 2 — agent loop on escalation (loop implemented; automatic trigger not yet):** Claude tool use (`check_existing_tickets`, `create_ticket`), intended only when classification is unsure or the case is high-risk. 5-step cap; lean tool results, because tool output is resent on every later step.

Why: in testing, one agent-loop email used 3,104 input tokens and 360 output tokens across 3 steps (input grew 835 → 954 → 1,315 as history rides along; output was 73 + 222 + 65). At the catalog rates checked on 18 Dec ($0.10 per million input, $0.50 per million output), that is an estimated ~$0.00049, versus $0.00001357 measured for one Qwen classification call — roughly 36x the cost if every email ran the Claude loop instead of the cheap single call.

## What was measured

- 7-category taxonomy with boundary rules (anger raises priority, never changes category).
- Structured-output validation with one repair retry: offline tests 1 pass / 5 rejections.
- 20-email batch baseline: **18/20** categories correct. Both misses were the same boundary — company questions (office address, partnership) classified as `product_question`.
- Eval loop in miniature: a boundary rule alone did not fix it (and first appeared not to work because the edit had not saved — verify the change landed before judging the model); rule + few-shot examples fixed both cases, a control then regressed (`product_question` → `api_integration` on a sandbox-access email), one more example fixed that. Final boundary test: **6/6**.
- Token discipline: Qwen output cut from 981 to 42 tokens per call, measured cost $0.000130 → $0.0000082 (about 16x cheaper), via `reasoning_effort="none"` plus `/no_think`; Claude Haiku thinking disabled for classification calls.
- Retries: transport layer retries 408/429/5xx/timeouts, max 3 attempts, exponential backoff + jitter; offline mocked-failure test passes (503 → success on attempt 3, 400 not retried). Separate from the validation repair retry; worst case is bounded at 2 × 3 = 6 calls.
- Streaming: one Claude Haiku confirmation streamed through AIRouter in 26 chunks; time to first token 0.90s vs 1.51s total, `stop_reason: end_turn`, 63 input / 95 output tokens. Streaming improves perceived latency; it does not reduce total generation time.

## Run it

Requires Python 3.12 and an AIRouter API key.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
echo "AIROUTER_API_KEY=<your-key>" > .env
python run_batch.py
```

Start with `llm_client.py` (provider adapter and validation), `agent.py` (Claude tool loop), `tools.py` (mocked tools), `retry.py` (transport retries), and `stream_demo.py` (streaming).

## Honest limitations

- Full 20-email set not re-run after the prompt fix; 18/20 is the recorded baseline, 6/6 is the boundary test. A fixed 30-case eval harness with before/after scores and cost per 1,000 tickets is the next milestone (31 Dec).
- If a repair retry fires, returned token counts cover only the second call; usage accounting to be fixed in the eval harness.
- Mocked ticket tools; no real ticket system, inbox, or customer data.
