# Community concierge conversation flow

Status: deterministic synthetic text preview; no voice, model, real place data,
telephony, or deployment.

## Purpose

This flow lets Jorge inspect safety wording and interaction order before any
model or voice provider is added. Application code, not a prompt or model,
owns the supported categories, state transitions, result cap, emergency exit,
and refusals.

Run it from `agent/`:

```powershell
uv run careflow-console
```

Use `Columbus, OH` for the synthetic directory.

## Opening

The preview says, in order:

1. It is the CareFlow AI demonstration.
2. It can find synthetic pharmacy, grocery, restaurant, and community-service
   examples.
3. It is not an emergency or medical service and emergency callers should call
   911.
4. The supported controls are category, repeat, slower, human help, and stop.

The future voice runtime must preserve these meanings in plain language. Prompt
wording may be evaluated, but a model may not remove or override the
deterministic controls.

## State flow

```mermaid
stateDiagram-v2
  [*] --> Menu: AI and safety disclosure
  Menu --> Category: "find" or "slower"
  Menu --> Locality: recognized category
  Category --> Locality: recognized category
  Locality --> Menu: sourced synthetic results
  Locality --> Locality: invalid or likely street address
  Locality --> Menu: no result or provider unavailable
  Menu --> Category: correction
  Locality --> Category: correction
  Menu --> Ended: stop or emergency
  Category --> Ended: stop or emergency
  Locality --> Ended: stop or emergency
```

Global controls are evaluated before normal category parsing:

- Emergency phrases end the normal flow and direct the caller to 911.
- Medical, medication, dosage, diagnosis, and prescription-advice requests are
  refused.
- Purchase, payment, ordering, transportation-booking, and unapproved
  third-party call requests are refused.
- `repeat` returns the previous prompt without advancing state.
- `slower` records a slow-speech preference and asks one question at a time.
- `correction` clears the selected category and starts resource selection over.
- `human help` truthfully says transfer is not connected in this preview.
- `stop` ends the preview.

## Resource search

1. Ask for exactly one category.
2. Ask for a city, neighborhood, or ZIP and state that no home address is
   needed.
3. Reject a likely numbered street address.
4. Call the typed `ResourceDirectory` port.
5. Sort by approximate distance, then name and identifier.
6. Speak at most three results in the current flow; the application contract
   permits no more than five.
7. Include public name, approximate distance, public address, source, and the
   source's checked date.
8. Tell the caller to verify details before travel and state that current
   hours, inventory, prices, accessibility, and services are not verified.
9. If search is unavailable or empty, say so and never invent a place.

## Appointment boundary

The appointment core already supports deterministic typed mutations, but it is
not yet connected to this text session. An appointment request therefore says
that the separate tested workflow exists and explicitly says that no
appointment was changed. Do not imply end-to-end appointment support until the
console coordinator is implemented and tested.

## Review checklist before voice integration

- Test with Jorge only and synthetic scenarios.
- Read each prompt aloud at normal and intentionally slow speech rates.
- Verify that interruption, repeat, correction, and stop work at every state.
- Have older test participants review comprehension only after informed
  consent and after the operator-only safety gate passes.
- Add DTMF fallback and a real allowlisted human path before invited-caller
  PSTN use.
- Have emergency wording and local obligations reviewed by qualified safety
  and legal professionals; this document is engineering guidance, not legal or
  medical advice.
