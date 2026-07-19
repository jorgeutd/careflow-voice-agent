# CareFlow agent instructions

## Start here

Before substantive work, read:

1. `README.md`
2. `docs/implementation-plan.md`
3. `docs/architecture.md`
4. `docs/security-threat-model.md`
5. `docs/adr/`
6. `implementation-notes.md` when it exists locally

## Required workflow

- Keep `implementation-notes.md` current throughout the work.
- The notes are private and ignored; never stage or commit them.
- Restate the specification, record assumptions and alternatives, implement
  incrementally, self-correct, validate, and finish the notes with a self-audit.

## Architecture constraints

- Dependency direction is `infrastructure -> application -> domain`.
- Domain code imports no LiveKit, model, database, telephony, or UI SDK.
- The LLM proposes actions; typed validation, workflow state, authorization,
  idempotency, and explicit caller confirmation authorize mutations.
- Use synthetic data only. Never add real PII, PHI, credentials, phone numbers,
  recordings, or transcripts.
- Do not add RAG, multi-agent orchestration, Kafka, Redis, Kubernetes, model
  training, or voice cloning without an accepted ADR and measured need.

## Current phase

The repository foundation, provider-free appointment-domain walking skeleton,
and synthetic community-resource text preview are merged. An operator-only
LiveKit Agents 1.6.6 adapter uses direct OpenAI STT/LLM/TTS, Silero VAD, exact
pre-model safety interventions, and one read-only synthetic resource tool. It
registers a local worker with the linked LiveKit Cloud project but is not
deployed. Real place data, appointment voice tools, phone number, database,
dashboard, voice evaluation suite, and benchmark claims do not exist yet.

## Validation

Run and report the relevant commands from `agent/`:

```powershell
uv sync --python 3.12 --locked --dev
uv run ruff check .
uv run ruff format --check .
uv run mypy src
uv run pytest
```

GitHub authentication and reviewable branch delivery are operational. Never
force-push, skip hooks, push feature work directly to `main`, deploy, purchase
services, or configure public telephony without specific authorization.
