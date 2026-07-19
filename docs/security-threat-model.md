# Security and privacy threat model

Status: initial design; update before each public deployment.

## Assets

- Provider and deployment credentials.
- Caller phone numbers and transfer destinations.
- Synthetic appointment and workflow records.
- Transcripts, recordings, prompts, traces, and tool payloads.
- Public telephony budget and availability.

## Trust boundaries

- PSTN caller to LiveKit media edge.
- LiveKit session to agent runtime.
- Agent runtime to model providers.
- Application ports to persistence and transfer providers.
- Operational data store to authenticated dashboard.
- CI/deployment system to production secrets.

## Primary threats and controls

### Prompt injection and tool abuse

- Treat all caller speech and transcripts as untrusted.
- Expose only state-appropriate tools.
- Validate all arguments with strict runtime schemas.
- Authorize and confirm mutations outside the model.
- Bound tool iterations, retries, call duration, and spend.

### Duplicate or conflicting mutations

- Require call/action idempotency keys.
- Use database uniqueness and transactional slot checks.
- Recap only the persisted result.

### Sensitive-data leakage

- Use synthetic data only.
- Redact phone numbers, free-form personal data, and authorization headers.
- Disable recordings by default.
- Keep retention short and support deletion.
- Prevent provider payloads and secrets from entering logs.

### Public telephony abuse

- Apply per-caller and global rate limits.
- Restrict supported countries and outbound destinations.
- Enforce operating hours, maximum call duration, concurrency, and budget caps.
- Alert on abnormal call volume, duration, transfer, and provider spend.

### Unsafe healthcare behavior

- State that the system is an AI portfolio demonstration.
- Prohibit diagnosis, medication advice, and insurance decisions.
- Route emergency language to an approved emergency message and human path.
- Test boundary cases and fail closed when intent is uncertain.

### Supply-chain compromise

- Lock dependencies and review updates.
- Run dependency, container, and secret scanning in CI.
- Use minimal container permissions and non-root execution.
- Sign or checksum release artifacts where supported.

## Open questions

- Final managed Postgres and dashboard-auth provider.
- Provider-specific retention and zero-data-retention configuration.
- Phone-number capabilities and whether Twilio is justified for SMS.
- Recording consent and retention policy if recordings are enabled for
  evaluation.
