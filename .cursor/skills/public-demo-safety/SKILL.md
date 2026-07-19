---
name: public-demo-safety
description: Reviews and gates CareFlow security, privacy, abuse prevention, healthcare-adjacent safety, and operational readiness. Use before telephony, public deployment, recording, transcript storage, human transfer, or any security-sensitive change.
---

# Public demo safety

## Scope statement

CareFlow is a synthetic portfolio demonstration, not a healthcare provider,
medical device, emergency service, EHR integration, or HIPAA-compliant product.
Every public surface must preserve that boundary and disclose the AI agent.

## Threat review

For each change, identify:

- Assets and personal data that could be exposed
- Caller, PSTN/SIP, provider, model, database, dashboard, and operator trust
  boundaries
- Untrusted inputs and prompt-injection paths
- Unauthorized read or mutation paths
- Abuse, denial-of-wallet, spam, and transfer-fraud paths
- Dependency timeout, partial failure, and recovery behavior
- Logs, recordings, transcripts, retention, and deletion behavior

Document mitigations and residual risk in the threat model or an ADR.

## Mandatory controls before public telephony

- AI and synthetic-demo disclosure
- No diagnosis, medication, insurance, or emergency-service claims
- Approved emergency message that exits the normal workflow
- Explicit confirmation before every mutation
- Strict tool schemas and server-side authorization
- Per-caller, per-number, and global rate limits
- Maximum call duration, concurrency, tool-loop, and retry limits
- Monthly budget alerts and an operational kill switch
- Operating hours or equivalent abuse controls
- Allowlisted transfer destinations
- Secret isolation and key rotation procedure
- Recording disabled by default
- Redaction of phone numbers, credentials, and free-form personal data
- Minimal retention with tested deletion
- Authenticated least-privilege dashboard
- Provider outage, database failure, transfer failure, and call-drop fallbacks
- Actionable alerts and a rollback/runbook owner

Never expose a public number while any mandatory control is missing.

## Privacy rules

Use synthetic data only. Do not request or store real resident, caregiver,
health, insurance, medication, or appointment information.

When a caller volunteers sensitive data:

1. Do not repeat unnecessary details.
2. Do not place it in structured logs.
3. Redirect the caller to the synthetic-demo boundary.
4. Offer a safe exit or allowlisted human path.
5. Apply the documented retention/deletion policy.

## Verification

Test:

- Prompt injection through speech and metadata
- Unauthorized appointment lookup
- Confirmation bypass and replay
- Enumeration and rate-limit behavior
- Long-call and repeated-tool abuse
- Secret and PII redaction
- Emergency and prohibited medical requests
- Transfer destination tampering
- Provider and database failures
- Budget exhaustion and kill-switch operation
- Dashboard authorization and accessibility

Record evidence. Passing unit tests alone is insufficient for public release.
