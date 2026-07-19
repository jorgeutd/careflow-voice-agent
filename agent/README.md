# CareFlow agent

Python package for the deterministic appointment workflow and the later
LiveKit voice runtime.

## Dependency direction

```text
infrastructure -> application -> domain
```

- `domain` owns entities, value objects, state transitions, policies, and
  domain errors.
- `application` owns commands, ports, orchestration, idempotency, confirmation,
  and cancellation.
- `infrastructure` implements provider, persistence, telephony, and telemetry
  ports.

The domain and application layers must remain testable without network access,
audio devices, provider credentials, or cloud resources.

Provider dependencies will be added only when their adapters are implemented
and tested. The only current runtime dependency is `tzdata`, which supplies the
IANA timezone database on systems such as Windows that do not bundle one.
