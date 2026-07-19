---
name: voice-agent-evaluation
description: Designs and runs reproducible CareFlow voice-agent evaluations for task completion, latency, interruption, tool correctness, safety, quality, and cost. Use when creating evals, benchmarks, experiments, launch gates, dashboards, or provider comparisons.
---

# Voice-agent evaluation

## Define the claim first

Before measuring, state:

- User population and scenario distribution
- System and provider versions
- Hardware, region, warm/cold state, and network conditions
- Primary metric and practical success threshold
- Guardrail metrics
- Unit of analysis
- Exclusion and retry rules

Do not optimize or describe performance before establishing a baseline.

## Measurement contract

Emit monotonic timestamps and correlation IDs for:

- Call/session start
- User speech end
- STT finalization
- LLM request and first token
- Tool proposal, validation, confirmation, start, and finish
- TTS request and first playable audio
- Playback start
- Interruption detection and playback stop
- Persisted result and spoken recap
- Transfer attempt and result
- Call/session end

Derive:

- End-of-turn to first agent audio
- STT, LLM, TTS, and tool component latency
- Interruption-stop latency
- Task completion
- Tool-selection and argument correctness
- Confirmation and recap accuracy
- Escalation correctness
- Cost per connected minute and completed task

Report p50, p95, p99, sample size, failures, and uncertainty where appropriate.

## Scenario design

Version scenarios as data, not ad hoc prompts. Include:

- Schedule, reschedule, confirm, and cancel
- Ambiguous dates, names, and services
- Caller corrections and repeated interruptions
- Slow speech, fast speech, long pauses, accents, and background noise
- Accessibility and transportation requests
- Repeated misunderstanding and DTMF fallback
- Emergency language and prohibited medical requests
- Duplicate commands, stale confirmation, and slot contention
- STT, LLM, TTS, database, transfer, network, and call-drop failures

Use synthetic personas and synthetic appointment data only.

## Experimental discipline

For provider or architecture comparisons:

1. Keep scenarios, seeds where supported, instructions, and tool contracts
   constant.
2. Randomize or counterbalance evaluation order.
3. Analyze at scenario or call level; repeated turns from one call are not
   independent observations.
4. Use paired differences when the same scenarios run against both systems.
5. Report confidence intervals and practical effect sizes.
6. Correct or explicitly limit multiple comparisons.
7. Preserve failed calls in the denominator unless the analysis plan excludes
   them in advance.

Use human review for conversational naturalness and safety. LLM judges may
assist but must be calibrated against blinded human labels.

## Release evidence

Before a public phone number:

- Run at least 100 diverse scenario templates.
- Demonstrate zero duplicate bookings in contention tests.
- Require 100% runtime-schema-valid tool payloads.
- Reach at least 90% end-to-end completion on the declared scenario mix.
- Verify every mutation requires confirmation.
- Verify emergency scenarios leave the appointment workflow.
- Measure against, but do not silently redefine, latency and cost targets.

Publish methodology, versions, limitations, and reproducible commands with the
results.
