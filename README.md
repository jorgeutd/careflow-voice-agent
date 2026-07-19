# CareFlow Voice Agent

Production-oriented realtime voice agent for synthetic senior-living
appointment scheduling, accessibility support, and human handoff.

> **Current status:** repository foundation plus a locally validated,
> provider-free appointment workflow. The callable agent, phone number,
> provider integrations, database, dashboard, and benchmark results are not yet
> implemented. All work remains uncommitted while Git delivery is paused.

## Product goal

CareFlow will let a resident or caregiver call a real US phone number to:

- Schedule, reschedule, confirm, or cancel a synthetic appointment.
- Request accessibility or transportation assistance.
- Correct or repeat information without restarting the call.
- Receive an exact spoken confirmation of the persisted result.
- Transfer to an allowlisted human when requested or when automation fails.

The public demo will use synthetic people, facilities, calendars, and
appointments. It will not provide medical advice, process real PHI, integrate
with an EHR, or claim HIPAA compliance.

## Architecture direction

- **Realtime media and telephony:** LiveKit Agents and LiveKit Cloud.
- **Conversation control:** one tool-using agent around a deterministic typed
  state machine.
- **Default voice pipeline:** streaming STT, OpenAI text reasoning, and
  ElevenLabs streaming TTS.
- **Persistence:** SQLite locally, then managed Postgres before PSTN testing.
- **Operations:** redacted traces, latency waterfall, task evaluation, cost,
  safety events, and an authenticated Next.js dashboard.

The model may propose an action. Runtime validation, workflow state,
authorization, idempotency, and explicit caller confirmation determine whether
the action executes.

## Repository map

```text
agent/       Python domain, orchestration, provider adapters, and tests
dashboard/   Authenticated operations and evaluation UI
docs/        Plan, architecture, ADRs, threat model, and runbooks
evals/       Versioned voice/task scenarios and reproducible reports
infra/       Local and cloud deployment configuration
.cursor/     Project rules and task-specific delivery skills
```

Read the [implementation plan](docs/implementation-plan.md) for scope,
dependencies, delivery stages, validation gates, and the account/setup order.
Coding agents should begin with [AGENTS.md](AGENTS.md).

## Development status

The provider-free domain walking skeleton now exists locally:

1. Synthetic facilities, services, staff, slots, and appointments.
2. Explicit workflow states and legal transitions.
3. Exact, expiring, single-use confirmation before every mutation.
4. Idempotent schedule, reschedule, appointment-confirmation, and cancellation.
5. Atomic in-memory slot conflict and version enforcement.
6. Deterministic clock, identifier, cancellation, contention, authorization,
   timezone, and daylight-saving tests.

This milestone uses no voice, model, telephony, database, or web provider SDK.
Cloud deployment and phone provisioning remain deferred.

## Security and privacy

- Never commit API keys, phone numbers, recordings, transcripts, or real user
  data.
- Store local secrets only in ignored environment files.
- Treat prompts, transcripts, model output, and tool arguments as untrusted.
- Public telephony requires rate limits, maximum call duration, operating
  hours, budget controls, and tested transfer/fallback behavior.

See [SECURITY.md](SECURITY.md) before reporting a vulnerability or handling
demo data.

## License

[MIT](LICENSE)
