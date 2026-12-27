import pytest
from dbt.adapters.plasma import PlasmaCredentials
from dbt_common.exceptions import DbtRuntimeError

PROFILE = {"path": "dev.plasma", "schema": "main"}


def load(**changes):
    data = {**PROFILE, **changes}
    PlasmaCredentials.validate(data)
    return PlasmaCredentials.from_dict(data)


def test_minimal_profile():
    credentials = load()

    assert credentials.type == "plasma"
    assert credentials.path == "dev.plasma"
    assert credentials.schema == "main"
    assert credentials.memory_limit is None


def test_connection_info_lists_every_option():
    assert dict(load(memory_limit="8GB").connection_info()) == {
        **PROFILE,
        "memory_limit": "8GB",
    }


@pytest.mark.parametrize("value", ["8GB", "512mb", "1.5 TB", "80%", "100%"])
def test_valid_memory_limit(value):
    assert load(memory_limit=value).memory_limit == value


@pytest.mark.parametrize("value", ["8", "lots", "0GB", "0%", "101%", "-1GB", 8, True])
def test_invalid_memory_limit(value):
    with pytest.raises(DbtRuntimeError, match="Invalid memory_limit"):
        load(memory_limit=value)


@pytest.mark.parametrize("name", ["path", "schema"])
@pytest.mark.parametrize("value", [None, "", " ", 3])
def test_required_options(name, value):
    with pytest.raises(DbtRuntimeError, match=f"Set '{name}'"):
        load(**{name: value})


@pytest.mark.parametrize("name", ["memorylimit", "database"])
def test_unknown_option(name):
    with pytest.raises(DbtRuntimeError, match=f"Unknown option: {name}"):
        load(**{name: "8GB"})


def test_loaded_credentials_are_still_valid():
    PlasmaCredentials.validate(load().to_dict())
