# CareFlow agent

Python package for the deterministic appointment workflow, bounded
community-resource discovery, local text preview, and later LiveKit voice
runtime.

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

Provider dependencies will be added only when their adapters are implemented
and tested. The only current runtime dependency is `tzdata`, which supplies the
IANA timezone database on systems such as Windows that do not bundle one.

## Local synthetic concierge

From this directory:

```powershell
uv sync --python 3.12 --locked --dev
uv run careflow-console
```

Choose a resource category, then enter `Columbus, OH`. Every place is synthetic.
The console uses no network, model, audio device, maps provider, secret, or
cloud resource.
