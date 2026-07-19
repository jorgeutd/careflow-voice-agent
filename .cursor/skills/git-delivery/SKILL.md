---
name: git-delivery
description: Delivers CareFlow changes through safe feature branches, Conventional Commits, pushes, and reviewable pull requests. Use when the user asks to commit, push, branch, open a PR, or prepare a milestone for GitHub.
---

# Git delivery

## Preconditions

Before every commit or push, run and inspect:

```powershell
git status --short --branch
git diff
git diff --staged
git config user.name
git config user.email
git remote -v
git log -5 --oneline
```

Stop when identity, account ownership, or remote destination is ambiguous. Do
not change Git configuration without explicit user direction.

Never stage:

- `.env*` except `.env.example`
- Credentials, private keys, real phone numbers, recordings, or transcripts
- `implementation-notes.md`
- Virtual environments, caches, build output, or provider payloads

Run a secret scan or focused credential-pattern search before the first push.

## Branch strategy

Do not push feature work directly to `main`. Use one coherent milestone per
branch:

```text
chore/repository-foundation
feat/appointment-domain
feat/local-voice-console
feat/webrtc-observability
feat/persistent-telephony
feat/operations-dashboard
test/voice-evaluation-suite
```

Before each new branch:

1. Confirm the current milestone is committed and pushed.
2. Return to `main`.
3. Pull with fast-forward only.
4. Create the next branch from updated `main`.

Do not stack branches unless the dependency is intentional and documented in
the pull request.

## Commit standard

Use Conventional Commits:

```text
type(scope): imperative description
```

Allowed types: `feat`, `fix`, `refactor`, `docs`, `test`, `chore`, `ci`,
`perf`, and `build`.

Keep the subject under 72 characters. Add a body for non-trivial changes that
explains motivation, safety constraints, and validation. Never mention AI
assistants or automation tooling.

Recommended foundation commit:

```text
chore(repo): establish project foundation
```

## Quality gate

From `agent/`, run:

```powershell
uv sync --python 3.12 --locked --dev
uv run ruff check .
uv run ruff format --check .
uv run mypy src
uv run pytest
```

Also inspect `git diff --check` and confirm documentation describes only
implemented behavior.

## Push and pull request

Push without force:

```powershell
git push -u origin HEAD
```

Create a pull request with:

- A concise outcome-focused title
- Summary of behavior and architecture
- Explicit test evidence
- Security/privacy effects
- Known limitations and deferred work
- A reviewer checklist

Do not skip hooks, force-push, rewrite shared history, merge your own PR, or
delete branches unless the user explicitly requests it.

## Failure handling

- Authentication failure: confirm it once, report the exact login action, and
  continue only local work.
- Hook failure: fix the cause and create a new commit; do not amend a rejected
  commit.
- CI failure: reproduce locally where possible, fix on the same branch, rerun
  the complete relevant gate, and push a normal follow-up commit.
- Unexpected unrelated changes: preserve them and ask before including them.
