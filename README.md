# dbt-plasma

Run [dbt](https://www.getdbt.com/) projects on [Plasma](https://github.com/frivol-io/plasma), a
dataframe and SQL engine with a Python API.

> [!WARNING]
> **You cannot build models yet.** dbt can read a Plasma profile and parse a project, but Plasma
> cannot run SQL yet, so commands that connect stop with an error. Follow the
> [v0.1 issues](https://github.com/frivol-io/dbt-plasma/issues) for progress.

## What it will do

| Feature | Issue |
|---|---|
| Connect to Plasma and pass `dbt debug` | [#2](https://github.com/frivol-io/dbt-plasma/issues/2) |
| Create, drop, rename and inspect tables and views | [#3](https://github.com/frivol-io/dbt-plasma/issues/3) |
| View, table and ephemeral models | [#4](https://github.com/frivol-io/dbt-plasma/issues/4) |
| Incremental models: append, merge, delete+insert | [#5](https://github.com/frivol-io/dbt-plasma/issues/5) |
| Seeds | [#6](https://github.com/frivol-io/dbt-plasma/issues/6) |
| Data tests and snapshots | [#7](https://github.com/frivol-io/dbt-plasma/issues/7) |
| Python models | [#8](https://github.com/frivol-io/dbt-plasma/issues/8) |
| Read and write files, locally and on S3, GCS and Azure | [#9](https://github.com/frivol-io/dbt-plasma/issues/9) |
| dbt's adapter test suite in CI | [#10](https://github.com/frivol-io/dbt-plasma/issues/10) |

## What it will look like

This is the target. It does not run yet.

An incremental SQL model:

```sql
{{ config(materialized="incremental", incremental_strategy="merge", unique_key="order_id") }}

select order_id, customer_id, amount, updated_at
from {{ ref("stg_orders") }}
{% if is_incremental() %}
where updated_at > (select max(updated_at) from {{ this }})
{% endif %}
```

A Python model, using Plasma's dataframe API:

```python
import plasma as pm


def model(dbt, session):
    dbt.config(materialized="table")
    orders = dbt.ref("stg_orders")
    return orders.group_by("customer_id").agg(pm.col("amount").sum().alias("revenue"))
```

## Try it

You need Python 3.11 or newer. Install from source:

```sh
python -m pip install dbt-core git+https://github.com/frivol-io/dbt-plasma
```

Add a profile to `~/.dbt/profiles.yml`. The first line must match `profile` in your
`dbt_project.yml`:

```yaml
my_project:
  target: dev
  outputs:
    dev:
      type: plasma
      path: dev.plasma
      schema: main
      memory_limit: 8GB
      threads: 4
```

| Option | Required | Meaning |
|---|---|---|
| `path` | Yes | Path to the Plasma database |
| `schema` | Yes | Default schema that dbt builds in |
| `memory_limit` | No | Most memory Plasma may use: a size (`8GB`) or a share of RAM (`80%`) |
| `threads` | No | How many models dbt runs at the same time. Default: 1 |

`dbt parse` works. `dbt debug` checks the profile, then reports that Plasma is not ready.

## Work on it

You need Python 3.11 or newer.

```sh
git clone https://github.com/frivol-io/dbt-plasma
cd dbt-plasma
python -m pip install -e '.[test]'
python -m pytest
```

| Read this | To find out |
|---|---|
| [CONTRIBUTING.md](CONTRIBUTING.md) | How to make a change and get it merged |
| [AGENTS.md](AGENTS.md) | Commands, code layout and rules, for people and coding agents |
| [COORDINATION.md](COORDINATION.md) | How coding agents pick up tickets without getting in each other's way |

## License

[Apache License 2.0](LICENSE)
