# Architecture

## Design principle

The language model participates in conversation; it does not own appointment
state or authorization. Domain rules remain deterministic and independently
testable.

## Context

CareFlow is a public portfolio demonstration of a senior-living appointment
voice agent. It handles synthetic scheduling workflows over realtime voice,
offers accessibility controls and human transfer, and exposes an operational
evaluation surface.

## Component view

```mermaid
flowchart LR
  Caller["Caller or caregiver"] --> Media["LiveKit SIP and realtime media"]
  Media --> Agent["LiveKit AgentSession"]
  Agent --> Policy["Conversation policy"]
  Policy --> Workflow["Appointment state machine"]
  Workflow --> Ports["Application ports"]
  Ports --> Database["Synthetic appointment database"]
  Ports --> Transfer["Human transfer"]
  Policy --> Models["STT, OpenAI, ElevenLabs"]
  Agent --> Observability["Redacted events, traces, and metrics"]
  Observability --> Dashboard["Operations dashboard"]
  Scenarios["Evaluation scenarios"] --> Agent
```

## Dependency view

```mermaid
flowchart TD
  Infrastructure["Infrastructure adapters"] --> Application["Application use cases"]
  Application --> Domain["Domain model and policies"]
  VoiceRuntime["LiveKit runtime"] --> Application
  Dashboard["Dashboard server"] --> Application
  Evals["Evaluation harness"] --> Application
```

The domain layer imports no provider SDKs. Application ports describe required
capabilities. Infrastructure adapters implement those ports.

## State ownership

- LiveKit owns realtime room/media state.
- The agent session owns transient turn and interruption state.
- The application layer owns workflow commands and idempotency.
- The persistence adapter is authoritative for slots, appointments,
  confirmation consumption, and idempotency results. It is in-memory for the
  current local milestone and will become a database adapter later.
- Provider output is untrusted input until validated.

## Mutation contract

Every schedule-changing action requires:

1. A legal workflow state.
2. A validated typed command.
3. Server-side authorization.
4. An idempotency key.
5. Explicit caller confirmation.
6. A transactional persistence write.
7. A recap generated from the persisted result, not model memory.

## Implemented provider-free core

The local walking skeleton now provides:

- Immutable, runtime-validated facility, service, staff, slot, and appointment
  entities with strong identifiers.
- IANA timezone resolution that rejects nonexistent local times and requires an
  explicit UTC offset for ambiguous daylight-saving times.
- Explicit appointment statuses and conversation workflow transitions.
- Typed schedule, reschedule, appointment-confirmation, and cancellation
  commands.
- Pending-action summaries and confirmations bound to the exact command,
  summary, workflow version, appointment version, and expiry.
- Application ports for clocks, identifiers, availability, and appointments.
- One atomic in-memory commit boundary for appointment versions, occupied slots,
  consumed confirmations, and idempotency records.
- Recaps built only from the appointment returned by persistence.

Pending actions are transient value objects in this milestone. Durable session
state, cross-process transactions, and database uniqueness constraints remain
requirements for the persistence milestone.

## Failure posture

- Cancellation propagates through STT, model, TTS, and tools.
- External calls use explicit deadlines and bounded retries.
- Duplicate requests return the prior idempotent result.
- A dependency failure never produces a fabricated success message.
- Repeated misunderstanding offers repeat, slower speech, DTMF, callback, or
  human transfer.
- Emergency language exits the appointment workflow.

Additional provider and persistence decisions will be recorded under
`docs/adr/` as those milestones begin.
