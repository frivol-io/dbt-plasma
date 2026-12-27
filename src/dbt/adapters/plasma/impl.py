from dbt.adapters.sql import SQLAdapter

from dbt.adapters.plasma.connections import PlasmaConnectionManager


class PlasmaAdapter(SQLAdapter):
    ConnectionManager = PlasmaConnectionManager

    @classmethod
    def date_function(cls) -> str:
        return "now()"

    @classmethod
    def is_cancelable(cls) -> bool:
        return False
