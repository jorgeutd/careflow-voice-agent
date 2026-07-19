# CareFlow operations dashboard

Reserved for the authenticated Next.js operations and evaluation interface.

Do not generate the application until the provider-free domain workflow and
callable voice path are stable. The first dashboard release will display:

- Redacted call and workflow timelines.
- Appointment outcome and escalation reason.
- Latency waterfall and interruption timing.
- Tool calls and validation failures.
- Safety events, provider errors, and cost.
- Replay/evaluation comparisons.

The dashboard is read-oriented. It must not bypass server-side authorization or
execute appointment mutations directly from the browser.
