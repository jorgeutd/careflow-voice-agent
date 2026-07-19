---
name: livekit-voice-integration
description: Integrates CareFlow with LiveKit Agents, model providers, realtime turns, telephony, deployment, and logs while preserving deterministic application boundaries. Use for LiveKit, STT, OpenAI, ElevenLabs, WebRTC, SIP, phone-number, or cloud-agent work.
---

# LiveKit voice integration

## Verify before coding

LiveKit Agents and CLI surfaces change. Before using an API or command:

1. Read current official LiveKit documentation.
2. Resolve the installed package version and `lk --version`.
3. Inspect the relevant `lk <command> --help`.
4. Record version-sensitive decisions in the private implementation log.

Do not generate another starter repository. Integrate into the existing
`agent/` package and preserve its architecture.

## Integration sequence

Add one boundary at a time:

1. A local text/console session using fake application ports.
2. LiveKit `AgentSession` and worker entry point.
3. VAD and turn handling.
4. Streaming STT.
5. OpenAI text reasoning with strictly validated tool proposals.
6. ElevenLabs streaming TTS.
7. Interruption and cancellation propagation.
8. WebRTC/playground validation.
9. Persistence and failure adapters.
10. Cloud deployment.
11. Inbound phone number and explicit dispatch rule.
12. Allowlisted human transfer.

Run a focused smoke test and capture latency spans after each provider addition.

## Boundary rules

- LiveKit and provider objects remain in `infrastructure`.
- Tools call application use cases; they do not write directly to storage.
- Treat transcripts, model output, tool arguments, metadata, and SIP headers as
  untrusted.
- Use strict schemas and explicit error mappings.
- Never tell the caller a write succeeded until the persisted result returns.
- Propagate cancellation through model generation, TTS, playback, and tools.
- Bound tool loops, retries, call duration, concurrency, and spend.

## Turn and interruption requirements

Capture timestamps for:

- User speech end and STT finalization
- LLM request and first token
- TTS request and first playable audio
- Playback start
- Interruption detected and playback stopped

When the caller interrupts:

1. Stop playback promptly.
2. Cancel superseded LLM/TTS work.
3. Preserve only committed state.
4. Discard or revalidate incomplete tool proposals.
5. Continue from deterministic workflow state.

## Secrets and data

Use ignored environment files locally and LiveKit Cloud secrets in deployment.
Never print keys or pass them as literal shell arguments that may enter history.
Disable recordings by default and redact phone numbers, authorization data, and
free-form caller content from logs.

## Local and cloud gates

Before cloud deployment:

- Domain and application tests pass.
- Local console and WebRTC paths pass.
- Provider timeouts and cancellation are tested.
- Deployment configuration and Docker build succeed.
- Required secrets are present without exposing values.
- Structured logs include call/session correlation IDs.

Current CLI intent, subject to `--help` verification:

```powershell
lk cloud auth
lk agent create .
lk agent status .
lk agent logs .
lk agent deploy .
```

Provision telephony only after cloud smoke tests. A LiveKit-managed inbound
number requires an explicit dispatch rule targeting the correct agent. Test
wrong-agent routing, no-worker behavior, hangup, and transfer failure before
publishing the number.
