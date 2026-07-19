# CareFlow Voice Agent

Production-oriented realtime voice agent for synthetic senior-living
appointment scheduling, bounded community-resource discovery, accessibility
support, and human handoff.

> **Current status:** the repository foundation, provider-free appointment
> workflow, and synthetic community-resource text preview are merged. The
> LiveKit Cloud project is linked locally, but the callable voice agent, real
> place-data provider, phone number, database, dashboard, and benchmark results
> do not exist yet.

## Product goal

CareFlow will let a resident or caregiver call a real US phone number to:

- Schedule, reschedule, confirm, or cancel a synthetic appointment.
- Find sourced public information for a nearby pharmacy, grocery store,
  restaurant, or community service using only a coarse location.
- Request accessibility or transportation assistance.
- Correct or repeat information without restarting the call.
- Receive an exact spoken confirmation of the persisted result.
- Transfer to an allowlisted human when requested or when automation fails.

The local preview uses synthetic people, facilities, calendars, appointments,
and public places. It will not provide medical or medication advice, verify
pharmacy inventory, make purchases, process real PHI, integrate with an EHR, or
claim HIPAA compliance.

## Architecture direction

- **Realtime media and telephony:** LiveKit Agents and LiveKit Cloud.
- **Conversation control:** one tool-using agent around a deterministic typed
  state machine.
- **Resource discovery:** a typed public-place search port with source,
  freshness, explicit no-result behavior, and a future provider adapter.
- **Default voice pipeline:** streaming STT, OpenAI text reasoning, and
  ElevenLabs streaming TTS.
- **Persistence:** SQLite locally, then managed Postgres before PSTN testing.
- **Operations:** redacted traces, latency waterfall, task evaluation, cost,
  safety events, and an authenticated Next.js dashboard.

The model may propose an action. Runtime validation, workflow state,
authorization, idempotency, and explicit caller confirmation determine whether
the action executes.

## Architecture at a glance

```mermaid
flowchart LR
    Caller["👤 Caller or caregiver"] --> LiveKit["☁️ LiveKit media"]
    LiveKit --> Session["🎙️ AgentSession"]
    Session --> Models["🧠 STT · OpenAI · TTS"]
    Models -->|"typed proposal"| Policy["🛡️ Validation and policy"]
    Policy --> Appointments["📅 Appointment state machine"]
    Policy --> Resources["📍 Community-resource finder"]
    Appointments --> Database["🗄️ Persistence port"]
    Resources --> Places["🗺️ Public place-data port"]
    Appointments -->|"persisted recap"| Session
    Resources -->|"sourced results"| Session
    Session --> Telemetry["📊 Redacted telemetry"]

    classDef implemented fill:#dcfce7,stroke:#16a34a,color:#14532d,stroke-width:2px;
    classDef planned fill:#e0e7ff,stroke:#4f46e5,color:#312e81,stroke-width:2px,stroke-dasharray:5 5;
    class Policy,Appointments,Resources implemented;
    class LiveKit,Session,Models,Database,Places,Telemetry planned;
```

- 🟢 Solid green components are implemented and provider-free.
- 🔵 Dashed blue components are planned integration boundaries, not deployed
  capabilities.

## Repository map

```text
agent/       Python domain, orchestration, provider adapters, and tests
dashboard/   Authenticated operations and evaluation UI
docs/        Plan, architecture, ADRs, threat model, and runbooks
evals/       Versioned voice/task scenarios and reproducible reports
infra/       Local and cloud deployment configuration
```

Read the [implementation plan](docs/implementation-plan.md) for scope,
dependencies, delivery stages, validation gates, and the account/setup order.
Review the [conversation flow](docs/conversation-flow.md) before changing
caller-facing prompts.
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

The merged community-concierge increment also includes typed resource records,
a deterministic synthetic directory, and an inspectable text-session flow with
AI disclosure, coarse-location collection, repeat, slower phrasing, correction,
emergency exit, and bounded unsupported-action behavior.

Run the synthetic text preview from `agent/`:

```powershell
uv run careflow-console
```

Use `Columbus, OH` to receive the synthetic examples. This milestone uses no
voice, model, telephony, database, maps, or web provider SDK. Cloud deployment
and phone provisioning remain deferred.

## Security and privacy

- Never commit API keys, phone numbers, recordings, transcripts, or real user
  data.
- Store local secrets only in ignored environment files.
- Treat prompts, transcripts, model output, and tool arguments as untrusted.
- Do not request a caller's home address for nearby-place discovery; use a city,
  neighborhood, or ZIP code.
- Public telephony requires rate limits, maximum call duration, operating
  hours, budget controls, and tested transfer/fallback behavior.

See [SECURITY.md](SECURITY.md) before reporting a vulnerability or handling
demo data.

## License

[MIT](LICENSE)
