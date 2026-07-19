# CareFlow agent instructions

## Start here

Before substantive work, read:

1. `README.md`
2. `docs/implementation-plan.md`
3. `docs/architecture.md`
4. `docs/security-threat-model.md`
5. `docs/adr/`
6. `.cursor/rules/principal-engineering.mdc`
7. `.cursor/skills/main-implement/SKILL.md`
8. The relevant task-specific file under `.cursor/skills/`
9. `implementation-notes.md` when it exists locally

## Required workflow

For substantive changes, follow `mainImplement <SPEC>`:

- Keep `implementation-notes.md` current throughout the work.
- The notes are private and ignored; never stage or commit them.
- Restate the specification, record assumptions and alternatives, implement
  incrementally, self-correct, validate, and finish the notes with a self-audit.

Task-specific skills:

- `ultrathink-principal-engineer` for explicitly requested, substantial
  architecture, implementation, research, evaluation, or teaching work. It is
  manual-only because its operating model is intentionally comprehensive.
- `git-delivery` for branches, commits, pushes, CI, and pull requests.
- `appointment-domain` for deterministic scheduling and confirmation.
- `livekit-voice-integration` for realtime, providers, and telephony.
- `voice-agent-evaluation` for benchmarks, experiments, and launch evidence.
- `public-demo-safety` for privacy, security, abuse controls, and release gates.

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

The repository contains a committed local foundation and provider-free
appointment-domain walking skeleton on `feat/appointment-foundation`. A
provider-free synthetic community-resource text preview is stacked on
`feat/community-concierge-console`. GitHub HTTPS authentication currently
blocks both pushes. The LiveKit agent, real place-data provider, phone number,
database, dashboard, evaluation suite, and benchmark claims do not exist yet.

## Validation

Run and report the relevant commands from `agent/`:

```powershell
uv sync --python 3.12 --locked --dev
uv run ruff check .
uv run ruff format --check .
uv run mypy src
uv run pytest
```

The user authorized reviewable branches, commits, pushes, and pull requests for
the current local milestones. Authentication must be repaired before retrying
remote delivery. Never force-push, skip hooks, push feature work directly to
`main`, deploy, purchase services, or configure public telephony without
specific authorization.
