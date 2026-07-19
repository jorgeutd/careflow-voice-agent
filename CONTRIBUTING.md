# Contributing

CareFlow is currently in its architecture and walking-skeleton phase.

## Before changing code

1. Read [the implementation plan](docs/implementation-plan.md).
2. Keep domain logic independent of LiveKit, model, database, and UI code.
3. Use synthetic data only.
4. For substantive work, follow the project `main-implement` skill and keep the
   ignored `implementation-notes.md` log current.
5. Add or update tests for behavior changes.

## Local quality gates

The concrete commands will be added when the Python and dashboard dependencies
are locked. At minimum, changes will be expected to pass:

- Formatting and linting.
- Static type checking.
- Unit and contract tests.
- Secret scanning.
- Relevant security, accessibility, and integration checks.

Do not claim checks passed unless they were executed and their results were
observed.

## Commits

Use Conventional Commits with an imperative subject under 72 characters, for
example:

```text
feat(workflow): add confirmed appointment transition
```

Do not commit secrets, local environment files, recordings, generated caches,
private implementation notes, or real personal/health data.
