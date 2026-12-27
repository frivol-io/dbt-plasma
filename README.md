# dbt-plasma

The [dbt](https://www.getdbt.com/) adapter for [Plasma](https://github.com/frivol-io/plasma), the
bloody fast dataframe and SQL engine written in Blood.

> [!WARNING]
> Pre-alpha. Work starts once Plasma supports the SQL statements and table writes dbt needs
> (see the [roadmap](https://github.com/frivol-io/plasma/milestones)).

## Goals

- SQL **and** Python models.
- Materializations: view, table, incremental (MERGE into Delta Lake and Iceberg), ephemeral.
- Seeds, tests, snapshots.
- Sources on local files and object storage (Parquet, CSV, JSON, Delta, Iceberg).

## Development

```sh
python -m pip install pytest
python -m pytest
just commits    # Conventional Commits, DCO sign-off, no AI attribution
```

Contribution rules are the same as Plasma's: see
[Plasma's CONTRIBUTING.md](https://github.com/frivol-io/plasma/blob/main/CONTRIBUTING.md).

## License

Apache License 2.0.
