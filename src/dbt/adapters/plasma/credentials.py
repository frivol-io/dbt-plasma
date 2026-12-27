import re
from dataclasses import dataclass, field
from typing import Any

from dbt.adapters.contracts.connection import Credentials
from dbt_common.exceptions import DbtRuntimeError

DATABASE = "plasma"
OPTIONS = ("path", "schema", "memory_limit")
REQUIRED = ("path", "schema")
SIZE = re.compile(r"(\d+(?:\.\d+)?)\s*(KB|MB|GB|TB|%)", re.IGNORECASE)


@dataclass
class PlasmaCredentials(Credentials):
    database: str = field(default=DATABASE, kw_only=True)
    path: str = field(kw_only=True)
    memory_limit: str | None = field(default=None, kw_only=True)

    @property
    def type(self) -> str:
        return "plasma"

    @property
    def unique_field(self) -> str:
        return self.path

    def _connection_keys(self) -> tuple[str, ...]:
        return OPTIONS

    @classmethod
    def validate(cls, data: dict[str, Any]) -> None:
        # dbt validates again after filling in the default database.
        unknown = sorted(set(data) - set(OPTIONS))
        if data.get("database") == DATABASE:
            unknown.remove("database")
        if unknown:
            raise DbtRuntimeError(
                f"Unknown option: {', '.join(unknown)}. Use only: {', '.join(OPTIONS)}."
            )
        for name in REQUIRED:
            value = data.get(name)
            if not isinstance(value, str) or not value.strip():
                raise DbtRuntimeError(f"Set '{name}' to a non-empty string.")
        validate_memory_limit(data.get("memory_limit"))


def validate_memory_limit(value: Any) -> None:
    if value is None:
        return
    match = SIZE.fullmatch(value.strip()) if isinstance(value, str) else None
    if match:
        amount, unit = float(match[1]), match[2]
        if amount > 0 and (unit != "%" or amount <= 100):
            return
    raise DbtRuntimeError(
        f"Invalid memory_limit: {value!r}. Use a size such as '8GB' or a share of RAM such as '80%'."
    )
