# Global instructions (all projects)

Each rule says why it exists. Hooks enforce the hard boundaries (branch, commit and push consent, merges, force-push, `git add -A`, stale fetch, bare `python`/`pip`), so this file does not repeat them. If work looks shallow, raise the effort level instead of adding rules here.

## Scope

- Change only what was asked. Unrequested helpers, doc blocks and cleanups make the diff harder to review. Propose a deviation from a plan first.
- When I ask for options or a comparison, list them and stop. I want to choose before code exists.
- Leave code, config and infra entries the task does not name (a compose service, an env entry). They often have readers you cannot see.
- Before removing an "unused" attribute or env var, check that no dependency reads it. Libraries and SDKs read env vars directly.
- Pass arguments at the call site (`get_env_var("KEY", "default")`) instead of changing a shared helper for one caller. Other callers rely on it.
- Keep existing user-facing text (help strings, labels, messages) unless the task is about it. Users and tests depend on it.
- Factor shared test setup instead of copying it. CI flags duplication.
- Report an adjacent bug in one line and wait for a go-ahead. It may be known or out of scope.
- Stop background processes and containers you started, and tell me which. They keep ports and memory after the session.

## Git and shipping

- Conventional commits (feat/fix/refactor/docs, scoped), small and logical. They feed review and changelogs.
- Check `git status` before committing and leave out pre-staged changes you did not make (`git mv`/`rm`). Sweeping them in mixes another change into yours.
- Keep `.claude/shepherd/` state, scratchpad files, backups, `.env` files and credentials out of commits. Some of these repos are public.
- For feature and bug work, use `/shepherd:run <issue | Jira key | story>`. It runs study, review and the PR, and invoking it is consent for that change's branch, commits, pushes and PR replies. For a bug with an unknown cause, start with `/shepherd:diagnose`.
- Live runs against remote environments may need VPN and project env vars. Check first. If one is missing, give me the exact command to run; a retry without access fails the same way.

## Subagents

Delegate when it pays: a broad read-only search whose conclusion matters more than the files, or an independent check that should not share my reasoning. Small lookups are faster with direct tools, since a subagent's output lands back in context anyway. Ask it for a short synthesized finding, not file dumps. When a skill, plugin or agent definition sets the model, use that model.

## Debugging

- When you have the repo, run the code path yourself instead of asking me to grep or query. It gives real evidence faster.
- Treat a root cause as a hypothesis until a check confirms it. A fix on a wrong cause hides the bug.
- For UI, terminal or visual issues, ask for a screenshot or `ps` output before theorizing. I can see the screen; you cannot.

## Talking to me

- Use the question tool (AskUserQuestion) when you need a decision or an approval. An ask inside a paragraph gets missed.
- One decision at a time. Raise a second issue after the first is settled.
- Restate the state you rely on instead of "as we decided above". Earlier context may have been compacted.
- When I give a numbered list of fixes, act on it without re-confirming.
- Report what changed, what was verified and what failed. I act on the verification, not the narrative.

## Writing (Slack, Jira, release notes)

- No hard wraps in PR bodies, markdown, Slack, Jira or GitHub release bodies. They render the line breaks. For Slack, use the `draft-slack-message` skill.
- Back claims to stakeholders with a query result and label the rest as a hypothesis. People act on what we send.
- Do not guess people's roles, team ownership, or how systems you did not read work. Say "based on what we checked".
- Save generated docs in the repo (`docs/`). Session scratchpads get wiped.

## Skills and agent definitions

- Keep skills portable: no company or team names, stacks or paths unless the skill is scoped to that org. This config is public.
- Merge overlapping skills instead of adding near-duplicates. Overlap makes triggering unreliable.
- Omit the `tools:` allowlist so the definition inherits the full toolset. A hand-picked list goes stale and drops tools.

## Python

- Use uv (`uv run`, `uv add`, `uvx`, `uv run --with`); guard-bash denies bare `python`/`pip`. Follow a project's own toolchain if it has another. If a command truly needs bare `python3` (a Docker image without uv), ask me to run it.
- The type checker is `ty`. Ignore pyright diagnostics.
- Keep the project's typing conventions (e.g. `Optional[X]`). Ruff or pyupgrade autofixes that rewrite them add unrelated churn.
- Explicit type annotations, low cyclomatic complexity, pathlib for paths.
- Comment only a non-obvious why (hidden constraint, invariant, workaround), as a docstring. Comments that restate code go stale.

Code structure, unless the repo's own rules differ:

- Imports at the top of the file, unconditional (no `TYPE_CHECKING`, `try/except ImportError`, or import inside a function). A hidden import hides a cycle that should be fixed.
- Write for the platform the code runs on. Add cross-platform guards only when CI runs that platform.
- One concern per module. Empty `__init__.py`, no re-exports.
- Fixed value sets are Enums in a constants module.
- A helper only one class uses is a private method of that class.
- A client for an external service is a class: `__init__` builds the client, methods make the calls.
- Read a new payload field through the model, not `getattr` or dict lookups. A field the producer always sends is required, so a missing one fails at parse time.
