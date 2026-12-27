import subprocess
import sys

import pytest
import yaml


@pytest.fixture
def project(tmp_path):
    def write(path, content):
        file = tmp_path / path
        file.parent.mkdir(exist_ok=True)
        file.write_text(content if isinstance(content, str) else yaml.safe_dump(content))

    write("dbt_project.yml", {"name": "demo", "version": "1.0", "profile": "demo"})
    write("models/orders.sql", "select 1 as id")
    write("models/totals.sql", "select count(*) as total from {{ ref('orders') }}")

    def run(command, **options):
        target = {"type": "plasma", "path": "dev.plasma", "schema": "main", **options}
        write("profiles.yml", {"demo": {"target": "dev", "outputs": {"dev": target}}})
        result = subprocess.run(
            [sys.executable, "-c", "from dbt.cli.main import cli; cli()"]
            + ["--no-send-anonymous-usage-stats", "--no-use-colors", command]
            + ["--profiles-dir", "."],
            cwd=tmp_path,
            capture_output=True,
            text=True,
        )
        return result.returncode, " ".join((result.stdout + result.stderr).split())

    return run


def test_parse_builds_a_manifest(project, tmp_path):
    code, output = project("parse", threads=2, memory_limit="8GB")

    assert code == 0, output
    assert (tmp_path / "target" / "manifest.json").exists()


def test_debug_says_that_plasma_is_not_ready(project):
    code, output = project("debug")

    assert code != 0
    assert "profiles.yml file [OK found and valid]" in output
    assert "Plasma cannot run SQL yet" in output


def test_bad_profile_names_the_option(project):
    code, output = project("debug", memory_limit="lots")

    assert code != 0
    assert "Invalid memory_limit: 'lots'" in output
