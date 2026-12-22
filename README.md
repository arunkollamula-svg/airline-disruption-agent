# Airline Disruption Agent

A bilingual (Arabic / English) AI agent that helps airline passengers when their flight is delayed or cancelled. It checks flight status, explains what the passenger is entitled to, rebooks, issues vouchers and hands over to a human agent when a case is outside its authority.

Built on Anthropic Claude with a layered agentic architecture: tools, guardrails in code, human-in-the-loop escalation, evaluation and an observability dashboard.

> **Dunes Air is a fictional airline.** All passengers, bookings and flights in this repository are synthetic.

## Status

🚧 Work in progress — built step by step.

- [x] Step 1: project setup and disruption policy
- [x] Step 2: synthetic flight and booking data
- [ ] Step 3: policy engine (compensation calculated in code)
- [ ] Step 4: airline tools with verification gate
- [ ] Step 5: Claude agent loop
- [ ] Step 6: guardrails (input and output)
- [ ] Step 7: API server
- [ ] Step 8: evaluation set and runner
- [ ] Step 9: React dashboard
- [ ] Step 10: CI, demo video

## Project structure

```
airline-disruption-agent/
├── app/          # agent, tools, policy engine, guardrails, API server
├── data/         # synthetic flights and bookings
├── policy/       # the airline's disruption policy (the agent's rule book)
├── evals/        # test cases and evaluation runner
├── dashboard/    # React dashboard: live agent trace and metrics
├── scripts/      # helper scripts (data generation)
└── tests/        # unit tests
```

## Policy

The agent's rules are in [`policy/disruption_policy.md`](policy/disruption_policy.md): identity verification, delay and cancellation entitlements, the agent's authority limit and when to escalate to a human.

## Setup

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env             # then add your Anthropic API key
```

## Synthetic data

The files in `data/` are written by a script, so they can be rebuilt at any time:

```bash
python scripts/generate_data.py
python -m pytest
```

The demo clock is fixed at 15 January 2027, 08:00 Kuwait time. `tests/scenarios.json` lists the situation behind each booking and what the policy says the passenger should get.

