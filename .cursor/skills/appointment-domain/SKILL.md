---
name: appointment-domain
description: Implements and reviews CareFlow appointment entities, deterministic workflow transitions, explicit confirmation, idempotency, and provider-free repository ports. Use for domain or application work involving availability, scheduling, rescheduling, confirmation, or cancellation.
---

# Appointment domain

## Invariants

Maintain dependency direction:

```text
infrastructure -> application -> domain
```

The domain must not import LiveKit, OpenAI, ElevenLabs, SQL clients, web
frameworks, or telephony SDKs.

Use timezone-aware datetimes and strong identifier value objects. Reject
ambiguous local times unless the facility timezone and offset resolve them.

## Mutation contract

The LLM may propose but never authorize a mutation. Schedule-changing commands
require:

1. A legal workflow state.
2. Runtime-validated typed input.
3. An exact pending-action summary.
4. Explicit caller confirmation bound to that action and version.
5. A stable idempotency key.
6. A transactional repository write with slot-conflict protection.
7. A recap built from the persisted result.

Changing any material field invalidates the previous confirmation. Expired,
replayed, mismatched, or already-consumed confirmations must fail closed.

## Implementation order

1. Define immutable identifiers, time ranges, statuses, and domain errors.
2. Define synthetic facility, service, staff, slot, and appointment entities.
3. Encode legal transitions without provider or persistence concerns.
4. Define application ports for clock, identifier generation, availability,
   appointments, idempotency, and telemetry.
5. Implement pending-action and confirmation use cases.
6. Implement create, reschedule, confirm, and cancel use cases.
7. Add deterministic in-memory adapters for tests.
8. Add persistence adapters only after contracts and tests stabilize.

Prefer explicit functions and dataclasses over a generic workflow engine.

## Required tests

Cover at least:

- Successful schedule, reschedule, confirm, and cancel
- No mutation before explicit confirmation
- Changed input invalidates confirmation
- Expired, stale, replayed, or mismatched confirmation
- Duplicate idempotency key returns the original result without a second write
- Same key with a different payload fails
- Slot unavailable before proposal
- Slot becomes unavailable between proposal and write
- Invalid status transition
- Appointment lookup does not expose unrelated records
- Cancellation or timeout propagates without fabricated success
- Timezone conversion and daylight-saving boundary behavior

Use fake clocks and deterministic identifiers. Avoid sleeps and wall-clock
dependencies.

## Completion gate

Run Ruff, mypy strict mode, and pytest. Review package imports to verify provider
independence. Update architecture documentation and the private implementation
log with actual behavior, limitations, and test evidence.
