"""Driver capability interface for Zagrosvp.

Defines the DriverCapability base class that all VPN/DNS drivers must implement.
Enables auto-discovery via the registry without manual registration.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Dict, Optional, Set


class DriverCapability(ABC):
    """Base class for all Zagrosvp core drivers.

    Each driver must implement:
    - name(): str - unique driver identifier
    - version(): str - driver version
    - support_cap(cap: str) -> bool - report capability support
    - install(params): async - install/initialize the core
    - generate_config(params): async - generate core config
    - start(): async - start the core service
    - stop(): async - stop the core service
    - status(): async - query core status
    - remove(): async - remove the core and clean up

    Additional capabilities (driver-specific):
    - set_psk, get_psk, rotate_psk (Snell)
    - manage_keys, get_ns_guide (DNSTT)
    - add_peer, remove_peer, add_domain_rule (various)
    - generate_config, get_traffic (common)
    """

    @abstractmethod
    def name(self) -> str:
        """Return the unique driver name/identifier."""
        return "unknown"

    @abstractmethod
    def version(self) -> str:
        """Return the driver version string."""
        return "0.1.0"

    @abstractmethod
    def support_cap(self, cap: str) -> bool:
        """Report whether this driver supports a given capability."""
        return False

    async def install(self, params: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Default install - can be overridden by subclasses."""
        return {"status": "not-implemented", "message": "Install not implemented"}

    async def generate_config(
        self, params: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Default generate_config - can be overridden by subclasses."""
        return {"status": "not-implemented", "message": "generate_config not implemented"}

    async def start(self) -> Dict[str, Any]:
        """Default start - can be overridden by subclasses."""
        return {"state": "not-implemented", "message": "Start not implemented"}

    async def stop(self) -> Dict[str, Any]:
        """Default stop - can be overridden by subclasses."""
        return {"state": "not-implemented", "message": "Stop not implemented"}

    async def status(self) -> Dict[str, Any]:
        """Default status - can be overridden by subclasses."""
        return {"state": "unknown", "message": "Status not available"}

    async def remove(self) -> Dict[str, Any]:
        """Default remove - can be overridden by subclasses."""
        return {"status": "not-implemented", "message": "Remove not implemented"}

    async def add_peer(self, peer_config: Dict[str, Any]) -> Dict[str, Any]:
        """Default add_peer - can be overridden by subclasses."""
        return {"status": "not-applicable", "message": "Peer management not supported"}

    async def remove_peer(self, peer_id: str) -> Dict[str, Any]:
        """Default remove_peer - can be overridden by subclasses."""
        return {"status": "not-applicable", "message": "Peer management not supported"}

    async def get_traffic(self) -> Dict[str, Any]:
        """Default get_traffic - can be overridden by subclasses."""
        return {"up": 0, "down": 0, "unit": "bytes"}

    async def set_psk(self, new_psk: str) -> Dict[str, Any]:
        """Default set_psk - can be overridden by subclasses."""
        return {"status": "not-implemented", "message": "PSK management not supported"}

    async def get_psk(self) -> Dict[str, Any]:
        """Default get_psk - can be overridden by subclasses."""
        return {"status": "not-implemented", "message": "PSK retrieval not supported"}

    async def rotate_psk(self) -> Dict[str, Any]:
        """Default rotate_psk - can be overridden by subclasses."""
        return {"status": "not-implemented", "message": "PSK rotation not supported"}

    async def add_domain_rule(self, domain: str, upstream: str) -> Dict[str, Any]:
        """Default add_domain_rule - can be overridden by subclasses."""
        return {"status": "not-implemented", "message": "Domain rule management not supported"}

    async def get_status(self) -> Dict[str, Any]:
        """Default get_status - can be overridden by subclasses."""
        return {"state": "unknown", "message": "Status not available"}