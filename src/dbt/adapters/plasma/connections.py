from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any

from dbt.adapters.contracts.connection import AdapterResponse, Connection
from dbt.adapters.exceptions import FailedToConnectError
from dbt.adapters.sql import SQLConnectionManager
from dbt_common.exceptions import DbtRuntimeError

NOT_AVAILABLE = (
    "Plasma cannot run SQL yet, so dbt cannot connect to it. "
    "Follow https://github.com/frivol-io/plasma/issues/135 for progress."
)


class PlasmaConnectionManager(SQLConnectionManager):
    TYPE = "plasma"

    @classmethod
    def open(cls, connection: Connection) -> Connection:
        raise FailedToConnectError(NOT_AVAILABLE)

    @contextmanager
    def exception_handler(self, sql: str) -> Iterator[None]:
        try:
            yield
        except DbtRuntimeError:
            raise
        except Exception as error:
            raise DbtRuntimeError(str(error)) from error

    def cancel(self, connection: Connection) -> None:
        raise DbtRuntimeError(NOT_AVAILABLE)

    @classmethod
    def get_response(cls, cursor: Any) -> AdapterResponse:
        raise DbtRuntimeError(NOT_AVAILABLE)
