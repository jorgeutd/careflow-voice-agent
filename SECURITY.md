# Security policy

## Supported versions

This project is pre-release. Security fixes apply to the latest commit on the
default branch until the first tagged release establishes a version policy.

## Reporting a vulnerability

Do not open a public issue containing exploit details, credentials, personal
data, phone numbers, call recordings, or transcripts.

Use GitHub's private vulnerability reporting feature when enabled. If private
reporting is unavailable, contact the repository owner through the contact
method listed on the GitHub profile and provide only the minimum information
needed to coordinate a secure report.

## Data policy

CareFlow is a synthetic portfolio demonstration:

- Do not enter real resident, caregiver, health, insurance, appointment, or
  facility data.
- Do not commit secrets, recordings, transcripts, provider payloads, or
  personal phone numbers.
- Recordings are disabled by default and require explicit consent plus a
  documented retention policy.
- Logs and traces must redact phone numbers, credentials, free-form personal
  data, and provider authorization headers.

## Agent-specific threat model

Treat caller speech, transcripts, prompts, retrieved content, model output, and
tool arguments as untrusted. Appointment mutations require:

1. A valid workflow state.
2. Runtime schema validation.
3. Server-side authorization.
4. An idempotency key.
5. Explicit caller confirmation.

Public telephony must not launch without call-duration limits, per-caller and
global rate limits, budget controls, tested emergency handling, and a reliable
human-transfer or callback fallback.
