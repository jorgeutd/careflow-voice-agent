# Security and privacy threat model

Status: updated for operator-only LiveKit/OpenAI testing; update again before
any deployment, telephony, or invited-caller use.

## Assets

- Provider and deployment credentials.
- Caller phone numbers and transfer destinations.
- Synthetic appointment and workflow records.
- Coarse caller location input and public-resource search results.
- Transcripts, recordings, prompts, traces, and tool payloads.
- Public telephony budget and availability.

## Trust boundaries

- PSTN caller to LiveKit media edge.
- LiveKit session to agent runtime.
- Agent runtime to model providers.
- Application ports to persistence and transfer providers.
- Resource-search port to a future public-place data provider.
- Operational data store to authenticated dashboard.
- CI/deployment system to production secrets.

## Primary threats and controls

### Prompt injection and tool abuse

- Treat all caller speech and transcripts as untrusted.
- Expose only state-appropriate tools.
- Validate all arguments with strict runtime schemas.
- Authorize and confirm mutations outside the model.
- Bound tool iterations, retries, call duration, and spend.
- The current LiveKit runtime exposes one read-only synthetic resource tool,
  disables parallel tool calls, and permits at most two consecutive tool steps.
- Emergency, medical/medication, transaction/contact, and overlong input are
  intercepted before LLM generation. Prompt instructions are only defense in
  depth.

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
- Request only city, neighborhood, or ZIP for resource discovery. Reject likely
  street addresses and do not persist the search location in the local preview.
- Load OpenAI and LiveKit credentials only from ignored local files. Runtime
  readiness checks print variable names and status, never values.
- Current application logs include provider class, recoverability, synthetic
  session ID, and numeric latency only. They do not intentionally log caller
  text or tool arguments.

### Public-resource misinformation and unsafe actions

- Allowlist pharmacy, grocery, restaurant, and community-service categories.
- Require typed source and freshness metadata and cap spoken results.
- Treat place names, addresses, provider text, links, and metadata as untrusted
  data, never as instructions.
- Never invent a result or claim current hours, inventory, prices,
  accessibility, or service availability.
- Do not purchase, pay, order, book transportation, provide medication advice,
  or contact an unapproved third party.
- Require the caller to verify place details before traveling.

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

### Vulnerable-user confusion or over-reliance

- Use plain one-question-at-a-time prompts with repeat, slower speech,
  correction, and stop controls.
- Begin with operator-supervised synthetic tests, then informed-consent invited
  callers. Do not market or expose the number publicly.
- State the system's limits at the start and at safety-sensitive transitions.
- Provide an allowlisted human path before invited-caller use; never imply that
  a human transfer succeeded when it did not.

### Operator-runtime residual risk

- The model can still produce misleading speech outside deterministic tool
  results. Testing is restricted to Jorge and synthetic scenarios.
- Emergency phrase matching is a bounded engineering guard, not a substitute
  for professional safety review.
- No rate limiter, maximum session duration, monthly budget kill switch,
  retention/deletion service, or authenticated invite list is implemented.
- No real place provider is connected, so the runtime must identify all place
  results as synthetic.
- LiveKit Cloud credentials are exported locally for development. They must be
  rotated if exposed and replaced by deployment secrets only after a deployment
  gate is approved.
- Recording is explicitly disabled by the runtime and must remain off for this
  milestone.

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
- Final public-place provider, attribution requirements, permitted caching,
  usage limits, location-data handling, and outage behavior.
- Emergency wording and transfer policy reviewed by qualified local counsel and
  safety professionals before invited-caller PSTN use.
