# AGENTS.md

Rules for everyone changing this repository, human or coding agent. `CLAUDE.md` links here.

dbt-plasma is the dbt adapter for [Plasma](https://github.com/frivol-io/plasma). It follows
Plasma's rules: read Plasma's
[AGENTS.md](https://github.com/frivol-io/plasma/blob/main/AGENTS.md) for the Definition of Done,
commit rules (Conventional Commits, DCO sign-off, rebase-only, no AI attribution) and the comment
rules (default to no comments).

## Commands

| Task | Command |
|---|---|
| Tests | `python -m pytest` |
| Commit checks | `just commits` |

## Layout

| Path | What lives there |
|---|---|
| `src/dbt/adapters/plasma/` | adapter, connection manager, relation and column classes |
| `src/dbt/include/plasma/` | macros and materializations (added with the adapter skeleton) |
| `tests/` | unit tests and the dbt adapter functional test suite |

## Models

Both SQL and Python models are first-class. Python models run through Plasma's Python API
(`import plasma as pm`); SQL models run through Plasma's SQL. Incremental models use `MERGE` on
Delta Lake or Iceberg tables.
