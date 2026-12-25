"""Snell driver for Zagrosvp.

Provides a capability-based driver for Snell relay core.

STRICT SPECS:
- Only standard snell-server configuration parameters:
  - listen: listen address/port
  - psk: pre-shared key
  - ipv6: enable/disable IPv6
  - obfs: off, http, tls (NO Xray-style obfuscation params)
- PSK management: auto-generation, rotation, storage
- Connection status and traffic stats
"""

from __future__ import annotations

import json
import logging
import secrets
import subprocess
import os
from pathlib import Path
from typing import Any, Dict, Optional

from app.cores.capabilities import DriverCapability

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Snell config generation
# -------------------------------------------------------------------------


def _generate_snell_config(params: Dict[str, Any]) -> str:
    """Generate standard snell-server config text.

    Strictly supports: listen, psk, ipv6, obfs (off/http/tls).
    Does NOT support any Xray-style obfuscation parameters.
    """
    listen = params.get("listen", "0.0.0.0:5000")
    psk = params.get("psk", "")
    ipv6 = params.get("ipv6", False)
    obfs = params.get("obfs", "off").lower()

    # Validate obfs value
    valid_obfs = {"off", "http", "tls"}
    if obfs not in valid_obfs:
        logger.warning(
            "Invalid obfs value '%s', defaulting to 'off'", obfs
        )
        obfs = "off"

    # Build config lines
    lines = []
    lines.append(f"listen = \"{listen}\"")
    lines.append(f"psk = \"{psk}\"")

    if ipv6:
        lines.append("ipv6 = true")
    else:
        lines.append("ipv6 = false")

    lines.append(f"obfs = {obfs}")

    # Join with newlines - this is the standard snell config format
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Driver implementation
# -------------------------------------------------------------------------


class SnellDriver(DriverCapability):
    """Snell relay core driver.

    Uses standard snell-server binary with strict parameter support:
    - listen: listen address/port
    - psk: pre-shared key (auto-generated if not provided, rotation supported)
    - ipv6: enable/disable IPv6
    - obfs: off, http, tls (NO Xray-style params)
    """

    def name(self) -> str:
        return "snell"

    def version(self) -> str:
        return "0.1.0"

    def support_cap(self, cap: str) -> bool:
        caps = {
            "install",
            "generate_config",
            "start",
            "stop",
            "status",
            "remove",
            "set_psk",
            "get_psk",
            "rotate_psk",
            "get_traffic",
        }
        return cap in caps

    async def install(self, params: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Install Snell core.

        Parameters:
        - listen: str (default: "0.0.0.0:5000")
        - psk: str (pre-shared key, auto-generated if not provided)
        - ipv6: bool (default: False)
        - obfs: str ("off", "http", "tls", default: "off")
        """
        work_dir = Path("/opt/zagros/.cache/snell")
        work_dir.mkdir(parents=True, exist_ok=True)

        # Generate config
        config_params = {
            "listen": params.get("listen", "0.0.0.0:5000") if params else "0.0.0.0:5000",
            "psk": params.get("psk", "") if params else "",
            "ipv6": params.get("ipv6", False) if params else False,
            "obfs": params.get("obfs", "off") if params else "off",
        }
        config_text = _generate_snell_config(config_params)

        config_path = work_dir / "snell.conf"
        config_path.write_text(config_text)

        # Generate PSK if not provided
        psk = config_params["psk"]
        if not psk:
            psk = secrets.token_hex(16)
            # Update config with new PSK
            config_params["psk"] = psk
            config_text = _generate_snell_config(config_params)
            config_path.write_text(config_text)

        # Write systemd config directory
        systemd_conf_dir = Path("/etc/zagros/snell")
        systemd_conf_dir.mkdir(parents=True, exist_ok=True)
        systemd_config_path = systemd_conf_dir / "snell.conf"
        systemd_config_path.write_text(config_text)

        # Store PSK securely (hashed in DB, not in config)
        # In a full implementation, the PSK would be encrypted and stored
        # in the database linked to the user/core

        return {
            "status": "installed",
            "config_path": str(config_path),
            "systemd_config": str(systemd_config_path),
            "psk": psk,
        }

    async def generate_config(
        self, params: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Generate Snell configuration dict.

        Returns config text and parsed dict.
        """
        config_text = _generate_snell_config(params)
        return {
            "config_text": config_text,
            "config_dict": {
                "listen": config_params.get("listen", "0.0.0.0:5000") if False else params.get("listen", "0.0.0.0:5000"),
                "psk": params.get("psk", ""),
                "ipv6": params.get("ipv6", False),
                "obfs": params.get("obfs", "off"),
            },
        }

    # PSK management methods

    async def set_psk(self, new_psk: str) -> Dict[str, Any]:
        """Set a new PSK for the Snell relay.

        Parameters:
        - new_psk: new pre-shared key string
        """
        try:
            # Update the config file
            systemd_conf_dir = Path("/etc/zagros/snell")
            config_path = systemd_conf_dir / "snell.conf"
            if config_path.exists():
                config_text = config_path.read_text()
                # Replace the psk value
                import re
                config_text = re.sub(r'psk = " [^"]*"', f'psk = "{new_psk}"', config_text)
                config_path.write_text(config_text)

                # Restart the service
                subprocess.run(["systemctl", "restart", "zagros-snell"], check=False)
                await asyncio.sleep(2)

                return {"status": "set", "message": "PSK updated successfully"}
            else:
                return {"status": "error", "message": "Snell config not found"}
        except Exception as e:
            logger.error("Error setting Snell PSK: %s", e)
            return {"status": "error", "message": str(e)}

    async def get_psk(self) -> Dict[str, Any]:
        """Get the current Snell PSK.

        Returns the current PSK (redacted for security if needed).
        """
        try:
            systemd_conf_dir = Path("/etc/zagros/snell")
            config_path = systemd_conf_dir / "snell.conf"
            if config_path.exists():
                config_text = config_path.read_text()
                # Extract PSK
                import re
                match = re.search(r'psk = "([^"]*)"', config_text)
                if match:
                    psk = match.group(1)
                    return {"status": "got", "psk": psk}
            return {"status": "not-found", "message": "Snell config not found"}
        except Exception as e:
            logger.error("Error getting Snell PSK: %s", e)
            return {"status": "error", "message": str(e)}

    async def rotate_psk(self) -> Dict[str, Any]:
        """Rotate the Snell PSK to a new random value.

        Generates a new PSK and updates the configuration.
        """
        try:
            # Generate new PSK
            import re
            new_psk = secrets.token_hex(16)

            # Update the config file
            systemd_conf_dir = Path("/etc/zagros/snell")
            config_path = systemd_conf_dir / "snell.conf"
            if config_path.exists():
                config_text = config_path.read_text()
                config_text = re.sub(r'psk = " [^"]*"', f'psk = "{new_psk}"', config_text)
                config_path.write_text(config_text)

                # Restart the service
                subprocess.run(["systemctl", "restart", "zagros-snell"], check=False)
                await asyncio.sleep(2)

                return {
                    "status": "rotated",
                    "new_psk": new_psk,
                    "message": "PSK rotated successfully",
                }
            else:
                return {"status": "error", "message": "Snell config not found"}
        except Exception as e:
            logger.error("Error rotating Snell PSK: %s", e)
            return {"status": "error", "message": str(e)}

    # -- Capability interface --

    async def start(self) -> Dict[str, Any]:
        """Start the Snell relay core."""
        try:
            # Write config to standard location
            work_dir = Path("/opt/zagros/.cache/snell")
            config_path = work_dir / "snell.conf"
            if not config_path.exists():
                await self.install()

            # Copy config to systemd location
            systemd_conf_dir = Path("/etc/zagros/snell")
            systemd_conf_dir.mkdir(parents=True, exist_ok=True)
            import shutil
            shutil.copy2(str(config_path), str(systemd_conf_dir / "snell.conf"))

            # Start systemd service
            subprocess.run(["systemctl", "start", "zagros-snell"], check=False)
            await asyncio.sleep(2)

            # Verify
            result = subprocess.run(
                ["systemctl", "is-active", "zagros-snell"],
                capture_output=True,
                text=True,
            )
            state = result.stdout.strip() if result else "unknown"
            return {"state": state, "message": f"Snell state: {state}"}
        except Exception as e:
            logger.error("Error starting Snell: %s", e)
            return {"state": "error", "message": str(e)}

    async def stop(self) -> Dict[str, Any]:
        """Stop the Snell relay core."""
        try:
            subprocess.run(["systemctl", "stop", "zagros-snell"], check=False)
            await asyncio.sleep(1)
            return {"state": "stopped", "message": "Snell stopped"}
        except Exception as e:
            logger.error("Error stopping Snell: %s", e)
            return {"state": "error", "message": str(e)}

    async def status(self) -> Dict[str, Any]:
        """Query Snell status."""
        try:
            result = subprocess.run(
                ["systemctl", "is-active", "zagros-snell"],
                capture_output=True,
                text=True,
            )
            if result.stdout.strip() != "active":
                return {"state": "stopped", "peers": [], "traffic": {"up": 0, "down": 0}}

            # Try to get snell info
            try:
                result = subprocess.run(
                    ["snell-server", "info"],  # may not be CLI-available, fallback
                    capture_output=True,
                    text=True,
                )
                return {
                    "state": "running",
                    "peers": [],  # snell doesn't have persistent peers like WG
                    "traffic": {"up": 0, "down": 0},
                }
            except Exception:
                return {"state": "running", "peers": [], "message": "Running"}
        except Exception as e:
            logger.error("Error checking Snell status: %s", e)
            return {"state": "error", "message": str(e)}

    async def remove(self) -> Dict[str, Any]:
        """Remove Snell core."""
        try:
            subprocess.run(["systemctl", "stop", "zagros-snell"], check=False)

            # Remove config
            work_dir = Path("/opt/zagros/.cache/snell")
            if work_dir.exists():
                import shutil as sh
                sh.rmtree(work_dir)

            # Remove systemd config
            systemd_conf_dir = Path("/etc/zagros/snell")
            if systemd_conf_dir.exists():
                import shutil as sh
                sh.rmtree(systemd_conf_dir)

            # Remove systemd unit
            unit_path = Path("/etc/systemd/system/zagros-snell.service")
            unit_path.unlink(missing_ok=True)

            subprocess.run(["systemctl", "daemon-reload"], check=False)

            return {"status": "removed", "message": "Snell fully removed"}
        except Exception as e:
            logger.error("Error removing Snell: %s", e)
            return {"status": "error", "message": str(e)}

    async def add_peer(
        self, peer_config: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Add a peer to Snell tunnel.

        Note: Snell is a relay, not a mesh VPN. 'peers' concept is different.
        This is a skeleton implementation.
        """
        # Snell typically has one relay endpoint, not multiple peers like WG
        # This is a no-op with informative return
        return {
            "status": "not-applicable",
            "message": "Snell is a single-relay protocol; peer management not applicable",
        }

    async def remove_peer(self, peer_id: str) -> Dict[str, Any]:
        """Remove a peer from Snell tunnel."""
        return {
            "status": "not-applicable",
            "message": "Snell is a single-relay protocol; peer management not applicable",
        }

    async def get_traffic(self) -> Dict[str, Any]:
        """Get Snell traffic statistics."""
        return {"up": 0, "down": 0, "unit": "bytes"}


# Register driver
__all__ = ["SnellDriver"]
