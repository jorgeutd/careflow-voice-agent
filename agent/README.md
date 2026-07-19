# CareFlow agent

Python package for the deterministic appointment workflow, bounded
community-resource discovery, local text preview, and operator-only LiveKit
voice runtime.

## Dependency direction

```text
infrastructure -> application -> domain
```

- `domain` owns entities, value objects, state transitions, policies, and
  domain errors.
- `application` owns commands, ports, orchestration, idempotency, confirmation,
  cancellation, resource-result policy, and deterministic concierge
  transitions.
- `infrastructure` implements provider, persistence, telephony, and telemetry
  ports.

The domain and application layers must remain testable without network access,
audio devices, provider credentials, or cloud resources.

Provider dependencies are confined to infrastructure. The runtime currently
uses `tzdata`, LiveKit Agents with the OpenAI and Silero plugins,
`python-dotenv`, and `httpx`. Domain and application tests do not require those
providers or network access.

## Local synthetic concierge

From this directory:

```powershell
uv sync --python 3.12 --locked --dev
uv run careflow-console
```

Choose a resource category, then enter `Columbus, OH`. Every place is synthetic.
The console uses no network, model, audio device, maps provider, secret, or
cloud resource.

## Operator-only LiveKit/OpenAI runtime

Keep `OPENAI_API_KEY` in the ignored repository-root `.env`. From the
repository root, export the linked LiveKit project credentials:

```powershell
lk app env --write --destination .env.local
```

Then return to `agent/` and validate:

```powershell
uv run careflow-config-check
```

Run the model path in increasing order of risk:

```powershell
uv run careflow-livekit console --text
uv run careflow-livekit console
lk agent dev --log-level INFO src/careflow_voice_agent/infrastructure/livekit_agent.py
```

The current agent is named `careflow-voice-agent`, uses direct OpenAI
STT/LLM/TTS, and exposes only the read-only synthetic resource tool. Recording,
deployment, telephony, real place data, and appointment voice mutations remain
disabled. See `../docs/livekit-operator-testing.md`.
