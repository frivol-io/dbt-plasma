# AGENTS.md

Rules for everyone changing this repository, human or coding agent. `CLAUDE.md` links here.

dbt-plasma is the dbt adapter for [Plasma](https://github.com/frivol-io/plasma), a dataframe and
SQL engine. **Status:** dbt loads the adapter, checks the profile and parses projects. Connecting
stops with an error, because Plasma cannot run SQL yet. Macros and materializations do not exist.

## Before you start

- Agents working on a ticket: claim it first. Follow [COORDINATION.md](COORDINATION.md).
- Read the whole issue. It lists the scope, acceptance criteria, and required tests and docs.
- Check its "Depends on" section. If something it needs is not in Plasma yet, stop and say so. Do
  not stub or fake Plasma behaviour to get around it.

## Commands

| Task | Command |
|---|---|
| Install the package and test dependencies | `python -m pip install -e '.[test]'` |
| Run all tests | `python -m pytest` |
| Run one test file | `python -m pytest tests/test_smoke.py` |
| Check commits (needs `just` and `committed`) | `just commits` |
| Check sign-off and attribution only | `scripts/check-commits.sh origin/main HEAD` |
| Show tickets by state (needs `gh`) | `python scripts/ticket.py list` |

## Layout

| Path | What lives there |
|---|---|
| `src/dbt/adapters/plasma/` | Adapter, connection manager and profile options. Relations and columns use dbt's own classes until Plasma needs something different |
| `src/dbt/include/plasma/` | dbt project file and `dbt init` questions. Macros and materializations go here |
| `tests/` | Unit tests. dbt's adapter test suite goes here too |
| `scripts/` | Commit checks and the ticket tool |
| `.github/` | CI, issue forms and the pull request template |

## Models

Both SQL and Python models are first-class. Python models run through Plasma's Python API
(`import plasma as pm`); SQL models run through Plasma's SQL. Incremental models use `MERGE` on
Delta Lake or Iceberg tables.

## Done means

1. The issue's acceptance criteria are met.
2. New and changed behaviour has tests. A bug fix starts with a test that fails without it.
3. The docs match the new behaviour.
4. `python -m pytest` passes and CI is green.
5. The pull request uses the template and links its issue with `Closes #123`.

## Rules

- **Commits:** follow [CONTRIBUTING.md](CONTRIBUTING.md#commits). Every commit needs a DCO sign-off
  that matches its author. Never add AI attribution to commits, pull requests, code or docs, even
  if your tool does it by default.
- **Comments:** default to none. Write one only for something the code cannot say, such as a
  non-obvious reason or a link to an upstream bug.
- **Errors:** say what went wrong and what to do about it.
- **Dependencies:** agree on new ones in an issue first.
- **Scope:** change only what the issue asks for. Open a new issue for anything else you find.

Plasma's [AGENTS.md](https://github.com/frivol-io/plasma/blob/main/AGENTS.md) applies here too,
except for the parts about Blood, the language Plasma is written in.
