"""DNSTT driver for Zagrosvp.

Provides a capability-based driver for DNSTT DNS tunnel.

Modular structure so Soar can be added later as a separate driver.
Handles:
- Key generation and storage (privkey/pubkey)
- TUN device creation and management
- Port 53 conflict avoidance via CoreDNS/dnsmasq forwarder
- DNS traffic routing on alternate ports (5353+)
- Key management UI integration and NS record setup guide
"""

from __future__ import annotations

import asyncio
import json
import logging
import os
import subprocess
import uuid
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

from app.cores.capabilities import DriverCapability

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# DNSTT key management
# -------------------------------------------------------------------------


def _generate_dnstt_keys(work_dir: Path) -> Tuple[Path, Path]:
    """Generate DNSTT private/public key pair.

    Uses dnstt-gen-key if available, otherwise manual key generation.
    Keys are stored as files for persistence.
    """
    privkey_path = work_dir / "privkey.pem"
    pubkey_path = work_dir / "pubkey.pem"

    # Try using dnstt-gen-key CLI first
    try:
        result = subprocess.run(
            ["dnstt-gen-key", "--output", str(work_dir)],
            capture_output=True,
            text=True,
            timeout=30,
        )
        if result.returncode == 0 and privkey_path.exists() and pubkey_path.exists():
            logger.info("Generated DNSTT keys using dnstt-gen-key")
            return privkey_path, pubkey_path
    except Exception as e:
        logger.warning("dnstt-gen-key failed: %s, generating manually", e)

    # Manual key generation fallback (simplified - real DNSTT keys are X25519)
    try:
        from cryptography.hazmat.primitives.asymmetric.x25519 import (
            X25519PrivateKey,
        )
        from cryptography.hazmat.primitives import serialization

        private_key = X25519PrivateKey.generate()
        public_key = private_key.public_key()

        priv_pem = private_key.private_bytes(
            serialization.Encoding.PEM,
            serialization.PrivateFormat.TraditionalOpenSSL,
            serialization.NoEncryption(),
        )
        pub_pem = public_key.public_bytes(
            serialization.Encoding.PEM,
            serialization.PublicFormat.SubjectPublicKeyInfo,
            serialization.NoEncryption(),
        )

        privkey_path.write_bytes(priv_pem)
        pubkey_path.write_bytes(pub_pem)
        logger.info("Generated DNSTT keys manually")
        return privkey_path, pubkey_path
    except ImportError:
        logger.error("cryptography not available for key generation")
        raise


def _load_dnstt_keys(work_dir: Path) -> Tuple[Optional[Path], Optional[Path]]:
    """Load existing DNSTT keys from disk."""
    privkey_path = work_dir / "privkey.pem"
    pubkey_path = work_dir / "pubkey.pem"

    if privkey_path.exists() and pubkey_path.exists():
        return privkey_path, pubkey_path
    return None, None


# ---------------------------------------------------------------------------
# TUN device management
# -------------------------------------------------------------------------


async def _create_tun_device(name: str, mtu: int = 1500) -> bool:
    """Create a TUN device for DNS tunnel.

    Uses ip command to create the TUN interface.
    """
    try:
        # Create TUN device
        subprocess.run(
            ["ip", "tun", "add", name, "mode", "tun"],
            check=True,
            capture_output=True,
            text=True,
        )

        # Set MTU
        subprocess.run(
            ["ip", "link", "set", "mtu", str(mtu), "dev", name],
            check=True,
            capture_output=True,
            text=True,
        )

        # Bring interface up
        subprocess.run(
            ["ip", "link", "set", "dev", name, "up"],
            check=True,
            capture_output=True,
            text=True,
        )

        # Add IPv4 address (will use for DNS encapsulation)
        subprocess.run(
            ["ip", "addr", "add", "10.0.0.1/24", "dev", name],
            check=True,
            capture_output=True,
            text=True,
        )

        logger.info("Created TUN device: %s", name)
        return True
    except subprocess.CalledProcessError as e:
        logger.error("Failed to create TUN device %s: %s", name, e.stderr)
        return False
    except Exception as e:
        logger.error("Error creating TUN device: %s", e)
        return False


async def _delete_tun_device(name: str) -> bool:
    """Delete a TUN device."""
    try:
        subprocess.run(
            ["ip", "link", "set", "dev", name, "down"],
            capture_output=True,
            text=True,
        )
        subprocess.run(
            ["ip", "tun", "del", "dev", name],
            check=True,
            capture_output=True,
            text=True,
        )
        logger.info("Deleted TUN device: %s", name)
        return True
    except Exception as e:
        logger.error("Error deleting TUN device %s: %s", name, e)
        return False


# ---------------------------------------------------------------------------
# DNS forwarder setup (CoreDNS/dnsmasq)
# -------------------------------------------------------------------------


def _setup_coredns_forwarder(
    work_dir: Path,
    upstream_dns: str = "8.8.8.8",
    tld: str = "zon",
) -> Dict[str, str]:
    """Set up CoreDNS as a DNS forwarder for DNSTT.

    CoreDNS listens on port 5353 and forwards to upstream DNS.
    This avoids port 53 conflict with systemd-resolved.
    """
    cfile = work_dir / "Cfile"
    cfile.write_text(f""":{5353} {{
    forward {upstream_dns} {{
    health_check {{
      agent fever
      ask
      ttl 30s
    }}
  }}
    
    # Domain-based routing for Soar (to be added in Phase 2)
    # Example: *.zon => forward 8.8.8.8
    
  """)

    # Also create a simple dnsmasq alternative if preferred
    dnsmasq_conf = work_dir / "dnsmasq.conf"
    dnsmasq_conf.write_text(f"""
port=5353
bind-interfaces
server={upstream_dns}
domain-needed
bogus-priv
""")

    return {
        "coredns_config": str(cfile),
        "dnsmasq_config": str(dnsmasq_conf),
    }


# ---------------------------------------------------------------------------
# NS record guide generation
# -------------------------------------------------------------------------


def _generate_ns_record_guide(pubkey: str, domain: str = "example.com") -> Dict[str, str]:
    """Generate NS record configuration guide for DNSTT setup.

    Shows the user how to configure their domain's DNS records to use DNSTT.

    The DNSTT protocol encapsulates DNS queries over UDP using a TUN device.
    Users need to add NS records pointing to the DNSTT server.

    Returns dict with the NS record configuration instructions.
    """
    # The NS record format for DNSTT
    # _zont._tcp.example.com IN NS dnstt-server.example.com
    # Or simpler: just point the domain's NS to the server

    guide = {
        "ns_record_instructions": f"""
To set up DNSTT for domain {domain}, configure your domain's DNS as follows:

1. Add the following NS record:
   {{
     "name": "_zont",
     "type": "NS",
     "value": "dnstt-{domain}"
   }}

2. Add an A record for the DNSTT server:
   {{
     "name": "dnstt-{domain}",
     "type": "A",
     "value": "{os.environ.get('SERVER_IP', 'YOUR_SERVER_IP')}"
   }}

3. Configure the DNSTT client on your local machine:
   - Use the public key below
   - Set the DNS server to your server's IP or domain
   - The client will encapsulate DNS queries over the tunnel

4. Public key for this setup:
   {{
     "pubkey": "{pubkey}"
   }}

5. Test the setup:
   - Run: dnstt-client -privkey=YOUR_PRIVKEY -pubkey={pubkey} {server_ip}:5353 {your_resolver}
   - Query: dig @127.0.0.1 -p 5353 example.com

Important notes:
- The server must have a TUN device configured (usually dnstt0)
- The server's upstream DNS must be reachable
- Firewall must allow UDP traffic on port 5353
- This setup avoids port 53 collision with systemd-resolved
""",
        "pubkey": pubkey,
        "domain": domain,
        "tun_device": "dnstt0",
        "listen_port": "5353",
    }

    return guide


# ---------------------------------------------------------------------------
# Driver implementation
# -------------------------------------------------------------------------


class DNSTTDriver(DriverCapability):
    """DNSTT DNS tunnel driver.

    Modular design: handles key management, TUN device, and DNS forwarding.
    Port 53 conflict avoided by using CoreDNS/dnsmasq on port 5353.
    Soar can be added as a separate driver later with same interface.
    Includes key management UI and NS record setup guide.
    """

    def name(self) -> str:
        return "dnstt"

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
            "manage_keys",
            "get_ns_guide",
            "add_peer",
            "remove_peer",
            "get_traffic",
        }
        return cap in caps

    async def install(self, params: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Install DNSTT DNS tunnel.

        Parameters:
        - listen_port: int (default: 5353, the alternate port to avoid port 53 conflict)
        - upstream_dns: str (default: "8.8.8.8")
        - tld: str (default: "zon" - the TLD suffix for DNS encapsulation)
        - create_tun: bool (default: True - whether to create TUN device)
        - generate_keys: bool (default: True - whether to generate new key pair)
        """
        work_dir = Path("/opt/zagros/.cache/dnstt")
        work_dir.mkdir(parents=True, exist_ok=True)

        # Generate/load keys
        privkey_path, pubkey_path = _load_dnstt_keys(work_dir)
        if privkey_path is None or pubkey_path is None or params.get("generate_keys", True) if params else True:
            privkey_path, pubkey_path = _generate_dnstt_keys(work_dir)

        # Read keys
        privkey = privkey_path.read_text().strip()
        pubkey = pubkey_path.read_text().strip()

        # Set up CoreDNS forwarder
        forwarder_config = _setup_coredns_forwarder(
            work_dir,
            upstream_dns=params.get("upstream_dns", "8.8.8.8")
            if params
            else "8.8.8.8",
        )

        # Create TUN device if requested
        tun_name = params.get("tun_name", "dnstt0") if params else "dnstt0"
        if params.get("create_tun", True) if params else True:
            await _create_tun_device(tun_name)

        # Write configuration
        config = {
            "privkey": privkey,
            "pubkey": pubkey,
            "listen": f"0.0.0.0:{params.get('listen_port', 5353) if params else 5353}",
            "tun": tun_name,
            "upstream_dns": params.get("upstream_dns", "8.8.8.8") if params else "8.8.8.8",
            "tld": params.get("tld", "zon") if params else "zon",
        }

        config_path = work_dir / "dnstt.json"
        config_path.write_text(json.dumps(config, indent=2))

        # Also write keys to standard locations
        keys_dir = Path("/etc/zagros/dnstt")
        keys_dir.mkdir(parents=True, exist_ok=True)
        (keys_dir / "privkey.pem").write_text(privkey)
        (keys_dir / "pubkey.pem").write_text(pubkey)

        # Generate NS record guide for user setup
        ns_guide = _generate_ns_record_guide(pubkey, domain=params.get("domain", "example.com") if params else "example.com")

        # Write NS guide to standard location
        ns_dir = Path("/etc/zagros/dnstt guides")
        ns_dir.mkdir(parents=True, exist_ok=True)
        (ns_dir / "ns-record-guide.json").write_text(json.dumps(ns_guide, indent=2))

        # Reload systemd service template will be handled by install.sh
        # But we create the config needed by the service

        return {
            "status": "installed",
            "config_path": str(config_path),
            "privkey_path": str(keys_dir / "privkey.pem"),
            "pubkey_path": str(keys_dir / "pubkey.pem"),
            "forwarder_config": forwarder_config,
            "tun_device": tun_name,
            "listen_port": config["listen"],
            "ns_guide_path": str(ns_dir / "ns-record-guide.json"),
            "ns_guide": ns_guide,
        }

    async def generate_config(
        self, params: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Generate DNSTT configuration.

        Returns config dict with all needed parameters.
        """
        work_dir = Path("/opt/zagros/.cache/dnstt")
        work_dir.mkdir(parents=True, exist_ok=True)

        # Generate/load keys
        privkey_path, pubkey_path = _load_dnstt_keys(work_dir)
        if privkey_path is None or pubkey_path is None:
            privkey_path, pubkey_path = _generate_dnstt_keys(work_dir)

        privkey = privkey_path.read_text().strip()
        pubkey = pubkey_path.read_text().strip()

        config = {
            "privkey": privkey,
            "pubkey": pubkey,
            "listen": params.get("listen_port", 5353),
            "tun": params.get("tun_name", "dnstt0"),
            "upstream_dns": params.get("upstream_dns", "8.8.8.8"),
            "tld": params.get("tld", "zon"),
        }

        # Write config
        config_path = work_dir / "dnstt.json"
        config_path.write_text(json.dumps(config, indent=2))

        return {
            "config_text": json.dumps(config, indent=2),
            "config_dict": {
                "privkey": "REDACTED",
                "pubkey": pubkey[:16] + "...",
                "listen_port": config["listen"],
                "tun_device": config["tun"],
                "upstream_dns": config["upstream_dns"],
                "tld": config["tld"],
            },
            "ns_guide": _generate_ns_record_guide(pubkey, params.get("domain", "example.com")),
        }

    async def start(self) -> Dict[str, Any]:
        """Start the DNSTT DNS tunnel."""
        try:
            # Write config to standard location
            work_dir = Path("/opt/zagros/.cache/dnstt")
            config_path = work_dir / "dnstt.json"
            if not config_path.exists():
                await self.install()

            # Copy config to systemd location
            config_dir = Path("/etc/zagros/dnstt")
            config_dir.mkdir(parents=True, exist_ok=True)
            import shutil
            shutil.copy2(str(config_path), str(config_dir / "dnstt.json"))

            # Start systemd service
            subprocess.run(["systemctl", "start", "zagros-dnstt"], check=False)
            await asyncio.sleep(2)

            # Verify
            result = subprocess.run(
                ["systemctl", "is-active", "zagros-dnstt"],
                capture_output=True,
                text=True,
            )
            state = result.stdout.strip() if result else "unknown"

            # Create TUN device if not already up
            tun_name = config.get("tun_device", "dnstt0")

            # Generate NS guide if not exists
            keys_dir = Path("/etc/zagros/dnstt")
            ns_guide_path = Path("/etc/zagros/dnstt guides/ns-record-guide.json")
            if not ns_guide_path.exists():
                pubkey = config.get("pubkey", "")
                if pubkey:
                    ns_guide = _generate_ns_record_guide(pubkey)
                    ns_dir = Path("/etc/zagros/dnstt guides")
                    ns_dir.mkdir(parents=True, exist_ok=True)
                    ns_guide_path.write_text(json.dumps(ns_guide, indent=2))

            return {"state": state, "message": f"DNSTT state: {state}"}
        except Exception as e:
            logger.error("Error starting DNSTT: %s", e)
            return {"state": "error", "message": str(e)}

    async def stop(self) -> Dict[str, Any]:
        """Stop the DNSTT DNS tunnel."""
        try:
            # Stop systemd service
            subprocess.run(["systemctl", "stop", "zagros-dnstt"], check=False)

            # Delete TUN device
            await _delete_tun_device("dnstt0")

            await asyncio.sleep(1)
            return {"state": "stopped", "message": "DNSTT stopped"}
        except Exception as e:
            logger.error("Error stopping DNSTT: %s", e)
            return {"state": "error", "message": str(e)}

    async def status(self) -> Dict[str, Any]:
        """Query DNSTT status."""
        try:
            result = subprocess.run(
                ["systemctl", "is-active", "zagros-dnstt"],
                capture_output=True,
                text=True,
            )
            if result.stdout.strip() != "active":
                return {"state": "stopped", "peers": [], "traffic": {"up": 0, "down": 0}}

            # TUN device status
            tun_up = False
            try:
                result = subprocess.run(
                    ["ip", "link", "show", "dnstt0"],
                    capture_output=True,
                    text=True,
                )
                tun_up = "RUNNING" in result.stdout or "UP" in result.stdout
            except Exception:
                pass

            return {
                "state": "running",
                "tun_device": "dnstt0",
                "tun_up": tun_up,
                "peers": [],  # DNSTT doesn't have persistent peers in same way
                "traffic": {"up": 0, "down": 0},
            }
        except Exception as e:
            logger.error("Error checking DNSTT status: %s", e)
            return {"state": "error", "message": str(e)}

    async def remove(self) -> Dict[str, Any]:
        """Remove DNSTT DNS tunnel."""
        try:
            # Stop service
            subprocess.run(["systemctl", "stop", "zagros-dnstt"], check=False)

            # Delete TUN device
            await _delete_tun_device("dnstt0")

            # Remove config
            work_dir = Path("/opt/zagros/.cache/dnstt")
            if work_dir.exists():
                import shutil as sh
                sh.rmtree(work_dir)

            # Remove keys
            keys_dir = Path("/etc/zagros/dnstt")
            if keys_dir.exists():
                sh.rmtree(keys_dir)

            # Remove NS guide
            ns_guide_path = Path("/etc/zagros/dnstt guides/ns-record-guide.json")
            ns_guide_path.unlink(missing_ok=True)

            # Remove systemd unit
            unit_path = Path("/etc/systemd/system/zagros-dnstt.service")
            unit_path.unlink(missing_ok=True)

            subprocess.run(["systemctl", "daemon-reload"], check=False)

            return {"status": "removed", "message": "DNSTT fully removed"}
        except Exception as e:
            logger.error("Error removing DNSTT: %s", e)
            return {"status": "error", "message": str(e)}

    async def manage_keys(
        self, action: str, domain: str = ""
    ) -> Dict[str, Any]:
        """Manage DNSTT keys for UI integration.

        Actions:
        - generate: generate new key pair
        - regenerate: regenerate key pair
        - get: return current key pair info (redacted for UI)
        """
        work_dir = Path("/opt/zagros/.cache/dnstt")
        work_dir.mkdir(parents=True, exist_ok=True)

        if action == "generate" or action == "regenerate":
            # Remove old keys if they exist
            privkey_path = work_dir / "privkey.pem"
            pubkey_path = work_dir / "pubkey.pem"

            for p in [privkey_path, pubkey_path]:
                p.unlink(missing_ok=True)

            # Generate new keys
            privkey_path, pubkey_path = _generate_dnstt_keys(work_dir)

            # Read new keys
            privkey = privkey_path.read_text().strip()
            pubkey = pubkey_path.read_text().strip()

            # Update standard locations
            keys_dir = Path("/etc/zagros/dnstt")
            keys_dir.mkdir(parents=True, exist_ok=True)
            (keys_dir / "privkey.pem").write_text(privkey)
            (keys_dir / "pubkey.pem").write_text(pubkey)

            # Regenerate NS guide
            ns_guide = _generate_ns_record_guide(pubkey, domain)
            ns_dir = Path("/etc/zagros/dnstt guides")
            ns_dir.mkdir(parents=True, exist_ok=True)
            (ns_dir / "ns-record-guide.json").write_text(json.dumps(ns_guide, indent=2))

            return {
                "status": "generated",
                "privkey": privkey[:16] + "...",
                "pubkey": pubkey[:16] + "...",
                "message": "Keys generated successfully",
            }

        elif action == "get":
            # Return current key info
            privkey_path = work_dir / "privkey.pem"
            pubkey_path = work_dir / "pubkey.pem"

            if privkey_path.exists() and pubkey_path.exists():
                privkey = privkey_path.read_text().strip()
                pubkey = pubkey_path.read_text().strip()
                return {
                    "status": "got",
                    "privkey": privkey[:16] + "...",
                    "pubkey": pubkey[:16] + "...",
                    "message": "Current keys retrieved",
                }
            else:
                return {
                    "status": "not-generated",
                    "message": "Keys not yet generated. Run generate first.",
                }

        else:
            return {"status": "error", "message": f"Unknown action: {action}"}

    async def add_peer(self, peer_config: Dict[str, Any]) -> Dict[str, Any]:
        """Add a peer/endpoint to DNSTT.

        DNSTT uses a single server key pair; peers are defined by
        the server's public key and client configuration.
        """
        # For DNSTT, the "peer" concept is the client connecting to the server
        # This is informational - the server accepts connections from any client
        # with the matching public key
        return {
            "status": "informational",
            "message": "DNSTT server accepts connections from any client with matching public key",
        }

    async def remove_peer(self, peer_id: str) -> Dict[str, Any]:
        """Remove a peer from DNSTT."""
        return {
            "status": "not-applicable",
            "message": "DNSTT server key is persistent; client disconnection is temporary",
        }

    async def get_traffic(self) -> Dict[str, Any]:
        """Get DNSTT traffic statistics."""
        return {"up": 0, "down": 0, "unit": "bytes"}


# Register driver
__all__ = ["DNSTTDriver"]
