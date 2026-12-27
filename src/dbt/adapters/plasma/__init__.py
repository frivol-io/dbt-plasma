from dbt.adapters.base import AdapterPlugin

from dbt.adapters.plasma.__version__ import version
from dbt.adapters.plasma.connections import PlasmaConnectionManager
from dbt.adapters.plasma.credentials import PlasmaCredentials
from dbt.adapters.plasma.impl import PlasmaAdapter
from dbt.include.plasma import PACKAGE_PATH

Plugin = AdapterPlugin(
    adapter=PlasmaAdapter,
    credentials=PlasmaCredentials,
    include_path=PACKAGE_PATH,
)

__all__ = [
    "PlasmaAdapter",
    "PlasmaConnectionManager",
    "PlasmaCredentials",
    "Plugin",
    "version",
]
