"""Driver registry for Zagrosvp.

Auto-discovers all VPN core drivers that implement DriverCapability
in the app.cores.drivers package. No manual registration needed.
"""

from __future__ import annotations

import importlib
import pkgutil
import logging

from app.cores.capabilities import DriverCapability

logger = logging.getLogger(__name__)


def discover_drivers(package_name: str = "app.cores.drivers") -> dict:
    """Discover all DriverCapability subclasses in the drivers package.

    Walks through all modules in the package and imports them,
    collecting any DriverCapability subclasses found.

    Returns:
        dict: Mapping of driver name -> driver class
    """
    drivers = {}

    try:
        package = importlib.import_module(package_name)
        package_path = getattr(package, "__path__", [])

        for importer, modname, ispkg in pkgutil.iter_modules(package_path):
            try:
                # Import the module
                full_modname = f"{package_name}.{modname}"
                module = importlib.import_module(full_modname)

                # Scan for DriverCapability subclasses
                for attr_name in dir(module):
                    attr = getattr(module, attr_name)
                    if (
                        isinstance(attr, type)
                        and issubclass(attr, DriverCapability)
                        and attr is not DriverCapability
                    ):
                        driver_name = attr().name()
                        drivers[driver_name] = attr
                        logger.info("Discovered driver: %s (%s)", driver_name, modname)
            except Exception as e:
                logger.warning("Failed to scan driver module %s: %s", modname, e)
    except Exception as e:
        logger.error("Failed to discover drivers from package %s: %s", package_name, e)

    return drivers


def get_driver(driver_name: str) -> type | None:
    """Get a driver class by name.

    Returns the DriverCapability subclass with the given name,
    or None if not found.
    """
    drivers = discover_drivers()
    return drivers.get(driver_name)


# Auto-discover drivers on module import
# This ensures all drivers in app/cores/drivers/ are automatically available
_discovered = discover_drivers()
__all__ = list(_discovered.keys())

# Log discovery summary
logger.info(
    "Registry initialized with %d driver(s): %s",
    len(__all__),
    ", ".join(sorted(__all__)),
)
