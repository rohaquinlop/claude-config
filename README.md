# claude-config

Personal Claude Code configuration: global instructions, skills, hooks,
and status line. Sanitized for public sharing — no org names, private repo
paths, credentials, or machine-specific data.

## Install

```
git clone <this-repo-url>
cd claude-config
./install.sh
```

This symlinks each file into `~/.claude/`, merging per-file into `hooks/`,
`skills/`, and `agents/` (stow-style) so any local-only files there are left
untouched. Anything it replaces is moved to
`~/.claude-config-backup-<timestamp>/` first, nothing else is deleted; dead
symlinks that point into this repo are removed. Safe to
re-run any time to pick up repo updates.

## Requirements

The Python hooks need these tools on `PATH`. Without them, the stop gate blocks with `command not found`.

- [ruff](https://docs.astral.sh/ruff/) and [ty](https://docs.astral.sh/ty/), used by `py-stop-gate.sh`: `uv tool install ruff`, `uv tool install ty`
- [complexipy](https://github.com/rohaquinlop/complexipy), used by `py-stop-gate.sh`: `uv tool install complexipy`
- [jscpd](https://github.com/kucherenko/jscpd) v4, used by `py-stop-gate.sh`: `bun add -g jscpd@4` (v5 adds color codes to its output)

`install.sh` needs [jq](https://jqlang.org) for the `strip-automode` git filter and stops if it is missing.

## What's here

- `claude/CLAUDE.md` — global instructions (all projects)
- `claude/settings.json` — model, hooks, status line, plugin marketplaces
- `claude/statusline.sh` — git branch, context usage, rate limit status line
- `claude/hooks/` — session hooks (`herdr-agent-state.sh` is a no-op unless
  the [herdr](https://herdr.app) terminal integration env vars are set;
  safe to keep even without herdr installed). `py-stop-gate.sh` runs ruff,
  ty, pytest, complexipy and jscpd once, when Claude stops, in Python
  projects (`pyproject.toml`) only. `guard-bash.py` (needs
  [uv](https://docs.astral.sh/uv/)) checks every Bash call and denies or
  asks on risky git, `gh pr merge`, and `python`/`pip` commands; extend it
  with `~/.claude/guard-bash.json`. A `<git-dir>/guard-bash/consent` file
  records chat approval for branch, push and default-branch commit asks.
  Tests: `uv run pytest`
- `claude/skills/` — reusable skills (git commit conventions, PR creation,
  handoff docs, explainer videos, social cards, etc.)

## What's intentionally excluded

Anything project-, org-, or machine-specific never leaves your local
`~/.claude/`: session history, `projects/`, `plans/`, caches, telemetry,
usage data, and `settings.local.json` (per-machine permission allowlist).
Claude Code writes an `autoMode` block with your org/repo details into
`~/.claude/settings.json`, which is a symlink to `claude/settings.json`.
`.gitattributes` runs `claude/settings.json` through the `strip-automode`
git filter (`jq --indent 2 'del(.autoMode)'`), which `install.sh` registers
in the clone's git config. `git add` stages the file without `autoMode`; the
working file keeps it until a checkout or pull rewrites `settings.json`, then
Claude Code regenerates it. CI runs `tests/test_public_config.py`, which fails if
`autoMode`, a `/Users/` path, or an email address is committed under
`claude/`.

## Before you push changes back here

Re-run a quick sanity check for anything sensitive before committing:

```
grep -rniE "api[_-]?key|token|secret|password|AKIA|-----BEGIN" claude/
```
