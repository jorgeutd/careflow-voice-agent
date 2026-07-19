# ADR 0001: Use LiveKit as the primary realtime runtime

- Status: Accepted for walking skeleton and v1
- Date: 2026-07-17

## Context

CareFlow needs inbound PSTN calling, realtime duplex audio, turn detection,
interruption handling, provider adapters, testability, deployment, telemetry,
and human transfer. The repository should demonstrate product and systems
engineering rather than rebuild a media server.

## Decision

Use LiveKit Agents for the Python agent runtime and LiveKit Cloud for initial
realtime media, telephony, deployment, and session observability.

Keep appointment workflow and provider contracts independent of LiveKit so the
runtime can be replaced without rewriting domain behavior.

## Alternatives considered

### Direct OpenAI Realtime SIP

Potentially fewer media components and a strong speech-to-speech baseline.
Rejected as the primary v1 path because it couples telephony, audio, model, and
session behavior to one provider and makes a controlled cascaded comparison
harder. It remains a planned experiment.

### TEN Framework

Capable realtime multimodal framework with SIP examples. Rejected for v1
because its broader polyglot runtime and quickstart dependencies add
operational complexity that does not improve the target appointment workflow.

### Moonshine

Promising on-device streaming speech toolkit. Rejected as the primary runtime
because it is not a PSTN/media orchestration layer. It remains a possible local
ASR benchmark.

### Build directly on Twilio media streams

Offers direct carrier control and SMS. Rejected for the walking skeleton
because it requires more transport, buffering, turn, and deployment code.
Twilio remains optional if SMS or carrier portability becomes a requirement.

## Consequences

- Positive: faster path to a callable, observable agent.
- Positive: provider adapters preserve STT/LLM/TTS choice.
- Positive: built-in media/session capabilities reduce custom realtime code.
- Negative: LiveKit Cloud becomes an initial operational dependency.
- Negative: cloud pricing, quotas, and telephony inventory must be monitored.
- Mitigation: keep domain/application layers provider-independent and validate
  the direct OpenAI path with paired evaluations before launch.

## Evidence that would revisit this decision

- LiveKit cannot meet measured latency, reliability, transfer, cost, or region
  requirements.
- A direct provider path materially improves task completion and safety at lower
  cost without unacceptable lock-in.
- Self-hosting becomes necessary for privacy or scale and exceeds the benefit
  of LiveKit Cloud management.
