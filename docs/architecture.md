# Architecture

## Design principle

The language model participates in conversation; it does not own appointment
state, authorization, resource-search policy, or safety transitions. Domain and
application rules remain deterministic and independently testable.

## Context

CareFlow is an invite-only community-concierge project intended to begin with
operator-supervised synthetic tests for older neighbors. It handles synthetic
scheduling and bounded public-resource discovery, offers accessibility controls
and human transfer, and will later expose an operational evaluation surface.

## Component view

```mermaid
flowchart LR
  Caller["Caller or caregiver"] --> Media["LiveKit SIP and realtime media"]
  Media --> Agent["LiveKit AgentSession"]
  Agent --> Policy["Conversation policy"]
  Policy --> Workflow["Appointment state machine"]
  Policy --> Finder["Community-resource finder"]
  Workflow --> Ports["Application ports"]
  Finder --> Directory["Public-resource directory port"]
  Ports --> Database["Synthetic appointment database"]
  Ports --> Transfer["Human transfer"]
  Policy --> Models["OpenAI STT, LLM, and TTS"]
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
- The application layer also owns the allowlisted resource categories,
  coarse-location contract, result cap, deterministic ordering, and
  conversation safety transitions.
- The persistence adapter is authoritative for slots, appointments,
  confirmation consumption, and idempotency results. It is in-memory for the
  current local milestone and will become a database adapter later.
- Provider output is untrusted input until validated.
- Resource-provider output is advisory public data. It must include source and
  freshness metadata and cannot authorize a purchase, medical action, transfer,
  or appointment mutation.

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

## Implemented community-resource slice

The stacked local increment adds:

- Immutable typed resource identifiers, categories, coarse localities, public
  addresses, source references, and source freshness.
- A provider-independent search port with deterministic distance/name ordering,
  a five-result hard cap, and explicit unavailable, no-result, and
  provider-integrity errors.
- A thread-safe in-memory directory containing clearly named synthetic places.
- A deterministic text-session state machine for disclosure, emergency exit,
  pharmacy/grocery/restaurant/community-service selection, coarse location,
  repeat, slower phrasing, correction, human-help boundaries, and stop.
- Refusal of medical/medication advice, purchases, payments, orders,
  transportation booking, and calls to unapproved third parties.

The preview does not geocode, browse the web, call a maps API, know current
hours or inventory, or persist location. The real public-data provider remains
an adapter decision that requires current documentation and an ADR.

## Implemented operator voice boundary

The first provider-backed infrastructure slice now adds:

- A LiveKit Agents 1.6.6 `AgentServer` with explicit dispatch name
  `careflow-voice-agent`.
- A direct OpenAI cascaded pipeline using `gpt-4o-mini-transcribe`,
  `gpt-4.1-mini`, and `gpt-4o-mini-tts`, plus Silero VAD.
- One strict, read-only function tool that calls the application resource
  finder, rejects likely street addresses, caps results at three, and returns
  source/freshness metadata.
- A pre-LLM turn hook that deterministically intercepts emergency,
  medical/medication, transaction/contact, and overlong input.
- A two-step tool-loop limit, bounded provider timeouts/retries, explicit
  recording disablement, generic provider failure speech, and metrics that do
  not log transcript content.
- Repository-relative loading from ignored `.env` and `.env.local` files
  without copying secrets from another project.

This runtime is an operator-only adapter. It does not expose appointment
commands, a real place provider, transfer, storage, SIP, or a deployed worker.
Prompt instructions remain defense in depth; only deterministic application
policy and typed tools may authorize future writes.

## Failure posture

- Cancellation must propagate through STT, model, TTS, and tools; this remains
  a measured voice-session gate.
- Current OpenAI calls use explicit bounded timeouts and retries.
- Duplicate requests return the prior idempotent result.
- A dependency failure never produces a fabricated success message.
- A failed or empty resource search explicitly says that CareFlow will not
  invent a place.
- Repeated misunderstanding offers repeat, slower speech, DTMF, callback, or
  human transfer.
- Emergency language exits the appointment workflow.

Additional provider and persistence decisions will be recorded under
`docs/adr/` as those milestones begin.
