# CareFlow Voice Agent implementation plan

Status: provider-free core merged; operator-only LiveKit/OpenAI runtime
implemented locally and registered with LiveKit Cloud; not deployed
Last updated: 2026-07-19

## Executive recommendation

Build a private, callable US community concierge that starts with
operator-supervised synthetic testing before invited older neighbors use it. A
caller can schedule, reschedule, confirm, or cancel a synthetic appointment;
find sourced public information for a nearby pharmacy, grocery store,
restaurant, or community service; request accessibility support; hear an exact
recap; and transfer to an allowlisted human when available.

Use LiveKit Agents and LiveKit Cloud for realtime media and later telephony.
Keep the business workflow in a typed deterministic state machine. The first
operator slice uses direct OpenAI STT, text reasoning, and TTS so one
project-scoped model credential can validate the full cascaded boundary.
Evaluate ElevenLabs TTS and OpenAI Realtime later behind the same contracts.

This is a synthetic portfolio demonstration. It must disclose that it is AI,
avoid medical advice, detect emergency language, minimize personal data, and
never claim HIPAA compliance or production healthcare authorization.

## Decisions locked for v1

- Repository: `jorgeutd/careflow-voice-agent`.
- Product: CareFlow Voice Agent.
- Pilot: operator first, then a small informed-consent invite list. The number
  is private and unpublished.
- Region: a US local inbound number; prefer Columbus `614`, then `380`, then
  another Ohio number subject to provider inventory.
- Runtime: Python LiveKit Agents with explicit SIP dispatch.
- Orchestration: one tool-using agent around an explicit state machine.
- Initial operator pipeline: direct OpenAI STT, text reasoning, and TTS with
  LiveKit VAD/turn handling. Provider alternatives require measured comparison.
- Experiment: OpenAI Realtime only after the controllable pipeline passes the
  release gates.
- Persistence: SQLite locally, then managed Postgres before PSTN deployment.
- Dashboard: authenticated Next.js operations and evaluation UI after the
  callable path works.
- Initial operating target: below `$50/month` and `$0.20/connected minute`,
  verified against provider dashboards before launch.
- Resource location: city, neighborhood, or ZIP only; do not request or retain a
  home address for public-place discovery.
- Explicit exclusions: real PHI, real EHRs, diagnosis, medication advice,
  pharmacy inventory claims, purchases, payments, third-party ordering,
  autonomous navigation or outbound calls, RAG, multi-agent routing, Kafka,
  Redis, Kubernetes, custom model training, and voice cloning.

## User flows

### Schedule

1. Answer the call and disclose that the caller is speaking with an AI demo.
2. Detect emergency language before normal intake.
3. Identify the synthetic facility and requested service.
4. Collect date/time preferences and accessibility or transportation needs.
5. Query availability through a typed read-only tool.
6. Read the chosen slot back and require explicit confirmation.
7. Create the appointment with a call/action idempotency key.
8. Read the exact persisted appointment back to the caller.
9. Offer repeat, correction, callback, or human transfer.

### Reschedule or cancel

1. Locate the synthetic appointment.
2. Confirm the appointment identity without exposing unrelated records.
3. Gather the requested change.
4. Read the consequence back and require explicit confirmation.
5. Apply one transactional, idempotent mutation.
6. Recap the persisted result.

### Find a community resource

1. Disclose that CareFlow is an AI demonstration and is not an emergency or
   medical service.
2. Accept only an allowlisted category: pharmacy, grocery, restaurant, or
   community service.
3. Ask for a city, neighborhood, or ZIP code and explicitly reject a likely
   street address.
4. Search through a typed provider port and cap the spoken list at three
   results by default and five at the contract boundary.
5. Read name, approximate distance, public address, source, and source
   freshness.
6. Tell the caller to verify details before travel. Do not claim current hours,
   inventory, price, accessibility, or service availability.
7. If the provider fails or finds nothing, say so and do not invent a place.

### Safety or failure

- Emergency language exits the normal workflow and delivers the approved
  emergency escalation script; the agent does not diagnose.
- Repeated misunderstanding offers DTMF, slower speech, repetition, callback,
  or human transfer.
- Provider or database failure does not invent success. The agent apologizes,
  records a synthetic callback request when possible, and transfers or ends
  gracefully.

## Architecture

```mermaid
flowchart LR
  Caller["Caller or caregiver"] --> PSTN["US phone number and PSTN"]
  PSTN --> LiveKit["LiveKit Cloud SIP and media"]
  LiveKit --> Session["Python AgentSession"]
  Session --> Turn["VAD and semantic turn handling"]
  Turn --> Policy["Conversation policy"]
  Policy --> Workflow["Typed appointment state machine"]
  Policy --> Finder["Typed community-resource finder"]
  Workflow --> Tools["Validated appointment tools"]
  Finder --> Places["Public-resource provider port"]
  Tools --> Postgres["Synthetic appointment database"]
  Policy --> Providers["STT, OpenAI LLM, ElevenLabs TTS"]
  Providers --> Session
  Workflow --> Transfer["Allowlisted human transfer"]
  Session --> Telemetry["Redacted traces, events, and metrics"]
  Telemetry --> Dashboard["Authenticated operations dashboard"]
  Evals["Scenario replay and audio evaluation"] --> Session
  Evals --> Dashboard
```

### Boundaries

- `domain`: appointment and community-resource entities, states, policies, and
  errors. It imports no LiveKit, model, database, maps, or web framework.
- `application`: commands, confirmations, idempotency, orchestration,
  cancellation, deterministic concierge transitions, resource result policy,
  and ports.
- `infrastructure`: LiveKit, model providers, persistence, notifications,
  telemetry, and fake adapters.
- `dashboard`: read-oriented operational and evaluation UI; it cannot bypass
  server-side authorization to execute appointment mutations.
- `evals`: versioned scenarios and measurements; it is not production runtime
  code.

## What Jorge must create or provide

Do not create or purchase everything at once.

### Completed

- Created and cloned the public `careflow-voice-agent` repository.
- Opened the repository locally.
- Installed and verified Python 3.12, `uv`, `pnpm`, Docker, Node.js, and the
  LiveKit CLI.
- Created the repository architecture, security model, environment contract,
  Python scaffold, locked dependencies, and SHA-pinned CI workflow.
- Passed local Ruff lint and format checks, mypy strict checking, and the
  appointment, resource, concierge, and LiveKit-boundary suite.
- Implemented the provider-free appointment walking skeleton with typed
  entities, deterministic transitions, exact caller confirmation, idempotency,
  authorization-scoped lookup, atomic in-memory slot conflict handling,
  persisted-result recaps, and daylight-saving boundary tests.
- Implemented the provider-free community-resource slice with typed source and
  freshness metadata, deterministic search ordering, synthetic places,
  explicit provider/no-result failure, coarse-location privacy, and a bounded
  local text-session flow.
- Created and locally linked the LiveKit Cloud project
  `careflow-voice-agent`; no agent, telephony, or cloud deployment was created.
- Added LiveKit Agents 1.6.6 with direct OpenAI STT/LLM/TTS, Silero VAD, one
  read-only synthetic resource tool, deterministic pre-model safety
  interventions, bounded provider calls/tool loops, recording disabled, and
  redacted per-turn latency/error logs.
- Exported LiveKit development credentials to an ignored `.env.local`, verified
  non-secret configuration readiness, passed an OpenAI credential/network
  check and minimal LLM request, and registered a local
  `careflow-voice-agent` worker with the US Central LiveKit Cloud region.

The foundation and appointment core were merged through pull request 1. The
community-concierge increment was merged through pull request 2. Git identity
and authenticated reviewable delivery are operational.

### After the scaffold

- Confirm Git, Python, `uv`, Node.js LTS, `pnpm`, Docker Desktop, and the
  LiveKit CLI. The implementation agent will inspect versions and install only
  missing prerequisites after approval.

### Before additional provider integration

- The project-scoped OpenAI key is configured locally and passed a minimal
  credential and LLM smoke test. Confirm provider budget and usage alerts
  before sustained testing.
- Create a dedicated ElevenLabs API key and select one stock voice with a
  commercially suitable license only after OpenAI TTS has a measured baseline.
- Configure the smallest practical provider budgets, rate limits, and usage
  alerts before any invited caller.
- Select a public-place data provider only after verifying its current API,
  attribution, caching, retention, accessibility, rate-limit, pricing, and
  production-usage terms. Record the decision in an ADR. No provider has been
  selected.

### Before telephone deployment

- Create a free managed Postgres project containing synthetic data only.
  Supabase is the default candidate because it can also provide dashboard
  authentication; confirm against current documentation before implementation.
- After console and WebRTC tests pass, assign a LiveKit US local phone number
  and bind an explicit SIP dispatch rule.
- Provide an allowlisted personal/test transfer number through a local secret.
  Never put the number in chat or Git.

### Near portfolio release

- Create a Vercel project for the authenticated dashboard.
- Approve public demo operating hours, maximum call duration, rate limits, and
  monthly budget.
- Add Twilio only if SMS, carrier portability, or outbound requirements justify
  the extra dependency.
- Record a consented 60–90 second demo using synthetic personas.

## Secret contract

Never paste secrets into chat, source, screenshots, fixtures, documentation, or
logs. The repository contains `.env.example` placeholders only. Real values go
into an ignored local environment file or the deployment secret manager.

Expected configuration:

```text
LIVEKIT_URL=
LIVEKIT_API_KEY=
LIVEKIT_API_SECRET=
OPENAI_API_KEY=
ELEVENLABS_API_KEY=
ELEVENLABS_VOICE_ID=
DATABASE_URL=
HUMAN_TRANSFER_PHONE_E164=
OPENAI_WEBHOOK_SECRET=
```

`OPENAI_WEBHOOK_SECRET` is deferred until the direct-SIP Realtime experiment.

## Delivery stages

1. **Repository foundation — merged**
   - Private implementation log, README, environment template, architecture
     docs, package scaffold, CI baseline, and secret scanning.
2. **Domain walking skeleton — merged**
   - Synthetic facilities/services, availability, appointment state machine,
     confirmation policy, fake adapters, and deterministic unit tests.
3. **Local text concierge — merged**
   - Synthetic community-resource directory, typed search contract, bounded
     prompt flow, emergency/medical/transaction boundaries, repeat, slower
     phrasing, correction, and an executable console.
4. **Operator LiveKit/OpenAI runtime — implemented locally**
   - AgentSession, direct OpenAI STT/LLM/TTS, Silero VAD, deterministic
     pre-model safety checks, strict synthetic resource tool, text/audio console
     commands, and a registered local Cloud worker.
5. **Measured WebRTC path**
   - Jorge-only browser/Agent Console scenarios plus spans for speech
     finalization, LLM first token, TTS first audio, playback, interruptions,
     and tools. No invited caller until this gate passes.
6. **Persistent callable slice**
   - Managed Postgres, migrations, unique slot constraint, LiveKit phone
     number, explicit dispatch, recap, hangup, and human transfer.
7. **Safety and reliability**
   - AI disclosure, emergency script, confirmation before writes, redaction,
     rate limits, spend limits, timeouts, circuit breakers, callback fallback,
     retention, and deletion.
8. **Evaluation and operations**
   - Authenticated dashboard, call-level traces, cost, scenario replay,
     task-clustered confidence intervals, synthetic monitoring, rollback, and
     runbooks.
9. **Provider experiment and launch**
   - Paired comparison with OpenAI Realtime, evidence-based selection, tagged
     release, benchmark report, demo video, and portfolio integration.

## Validation gates

- Zero duplicate bookings under concurrent slot tests.
- All tool payloads pass runtime schema validation.
- Every mutation requires the correct state and explicit caller confirmation.
- Emergency scenarios always leave the normal appointment workflow.
- No medical advice or success claims when a dependency fails.
- No purchase, payment, third-party order, unapproved call, or fabricated
  public-place result.
- Resource searches request only coarse location and surface source/freshness.
- At least 100 scenario templates before public launch, analyzed by task,
  noise, speech rate, interruption, and accessibility condition.
- Establish latency baselines before optimizing; initial targets are p95
  end-of-turn-to-first-audio below `1.2 s` and p95 interruption stop below
  `250 ms`.
- Publish hardware, provider/model versions, workload, warm/cold state,
  methodology, uncertainty, and cost.
- Dashboard meets WCAG 2.1 AA, including keyboard navigation, visible focus,
  screen-reader semantics, and understandable errors.
- Rollback, deletion, provider outage, transfer failure, call drop, and budget
  exhaustion paths are tested.

## Planned repository layout

```text
.
├── .github/workflows/
├── agent/
│   ├── src/careflow_voice_agent/
│   │   ├── domain/
│   │   ├── application/
│   │   └── infrastructure/
│   └── tests/
├── dashboard/
├── docs/
│   ├── adr/
│   ├── architecture.md
│   ├── implementation-plan.md
│   ├── security-threat-model.md
│   └── runbooks/
├── evals/
├── infra/
├── .env.example
├── .gitignore
├── CONTRIBUTING.md
├── LICENSE
├── README.md
└── SECURITY.md
```

## Research basis

- [LiveKit Agents](https://github.com/livekit/agents)
- [LiveKit telephony](https://docs.livekit.io/agents/start/telephony)
- [LiveKit voice-agent setup](https://docs.livekit.io/agents/start/voice-ai)
- [LiveKit pricing](https://livekit.io/pricing)
- [OpenAI Realtime SIP](https://developers.openai.com/api/docs/guides/realtime-sip)
- [OpenAI production practices](https://developers.openai.com/api/docs/guides/production-best-practices)
- [ElevenLabs API pricing](https://elevenlabs.io/pricing/api)
- [ElevenLabs realtime TTS](https://elevenlabs.io/docs/eleven-api/guides/how-to/websockets/realtime-tts)
- [TEN Framework](https://github.com/TEN-framework/ten-framework)
- [Moonshine](https://github.com/moonshine-ai/moonshine)
