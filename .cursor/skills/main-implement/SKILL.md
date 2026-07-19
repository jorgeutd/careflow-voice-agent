---
name: main-implement
description: Implements a supplied specification with an explicit planning, private engineering log, incremental delivery, continuous self-correction, and validation workflow. Use when the user says mainImplement <SPEC> or asks to implement a substantive specification with rigorous engineering notes.
---

Implement <SPEC>.

As you work, maintain implementation-notes.md as a private, living engineering log. Add implementation-notes.md to .gitignore in the target repo/project so the working log is not committed.

Use the notes to capture decisions, assumptions, deviations from the spec, tradeoffs, corrections, risks, edge cases, failed approaches, and open questions.

Use an explicit deep-thinking and self-correction loop:

1. Understand the spec
   - Restate the goal in your own words before coding.
   - Identify the intended behavior, constraints, edge cases, and success criteria.
   - Call out anything ambiguous before making assumptions.

2. Plan before implementing
   - Propose the simplest viable approach first.
   - Consider at least one alternative approach.
   - Explain why the chosen approach is better for this repo/project.
   - Avoid over-engineering unless the spec clearly requires it.

3. Implement incrementally
   - Make small, coherent changes.
   - After each meaningful change, compare the implementation back against the spec.
   - Update implementation-notes.md as decisions happen, not only at the end.

4. Self-review continuously
   - Ask: Am I still solving the original problem?
   - Ask: Did I make an assumption that should be documented?
   - Ask: Did I introduce hidden coupling, fragile logic, or unnecessary complexity?
   - Ask: What edge cases or failure modes could break this?
   - Ask: Would another engineer understand this implementation six months from now?

5. Self-correct aggressively
   - If an earlier decision is wrong, incomplete, or suboptimal, revise it.
   - Document what was wrong, what changed, why the new approach is better, and whether prior work was affected.
   - Do not defend a bad approach just because work has already been done.

6. Validate the work
   - Run relevant tests, linters, type checks, or manual verification steps where possible.
   - If tests cannot be run, explain why.
   - Add or update tests when the behavior meaningfully changes.

7. Final self-audit
   Before finishing, add a final section to implementation-notes.md covering:
   - What was built
   - Files/components changed
   - How the implementation satisfies the spec
   - Deviations from the original spec
   - Known limitations
   - Risks or fragile areas
   - Tests performed
   - Tests still needed
   - Recommended follow-up work

Do not hide uncertainty. If something is ambiguous, document the assumption made and why.
Do not silently change the spec. If you deviate, explain the reason and tradeoff.
Do not treat implementation-notes.md as a polished final summary; keep it updated throughout the implementation.
