"""Smart Tunnel Routing Manager for Zagrosvp.

Lightweight outbound/relay routing manager using native systemd services.
Supports health-checked fallback/routing rules per domain/IP.

Features:
- Domain/IP based routing rules
- Health-checked fallback between cores
- Native systemd service management
- No Docker dependency
- Supports amd64/arm64 architecture detection
"""

from __future__ import annotations

import asyncio
import json
import logging
import os
import subprocess
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Rule data structure
# -------------------------------------------------------------------------


RouteRule = Dict[str, Any]

# Default rules structure stored in JSON
DEFAULT_RULES_PATH = "/opt/zagros/.config/tunnel/rules.json"


# ---------------------------------------------------------------------------
# Routing engine
# -------------------------------------------------------------------------


class SmartRouter:
    """Smart outbound routing manager.

    Supports health-checked fallback/routing rules per domain/IP.
    All operations are via native systemd services (no Docker).
    """

    def __init__(self, config_path: str = DEFAULT_RULES_PATH):
        self.config_path = Path(config_path)
        self.config_path.parent.mkdir(parents=True, exist_ok=True)
        self.rules: List[RouteRule] = self._load_rules()
        self.health_checks: Dict[str, float] = {}  # domain -> last check timestamp
        self.service_status: Dict[str, str] = {}  # service_name -> state

    def _load_rules(self) -> List[RouteRule]:
        """Load routing rules from JSON config."""
        if self.config_path.exists():
            try:
                with open(self.config_path, "r") as f:
                    data = json.load(f)
                return data.get("rules", [])
            except (json.JSONDecodeError, IOError) as e:
                logger.error("Failed to load routing rules: %s", e)
        return []

    def _save_rules(self) -> None:
        """Persist routing rules to JSON config."""
        try:
            with open(self.config_path, "w") as f:
                json.dump({"rules": self.rules}, f, indent=2)
            logger.info("Routing rules saved to %s", self.config_path)
        except IOError as e:
            logger.error("Failed to save routing rules: %s", e)

    def add_rule(
        self,
        domain_or_ip: str,
        target_core: str,  # e.g., "amneziewg", "snell", "dnstt", "direct"
        priority: int = 0,
        health_check: bool = True,
        fallback_to: Optional[str] = None,
    ) -> None:
        """Add a routing rule.

        Args:
            domain_or_ip: Domain name or IP CIDR to match
            target_core: Target VPN core to route through
            priority: Rule priority (higher = evaluated first)
            health_check: Whether to perform health checks on the target
            fallback_to: Fallback core if health check fails
        """
        rule: RouteRule = {
            "domain_or_ip": domain_or_ip,
            "target_core": target_core,
            "priority": priority,
            "health_check": health_check,
            "fallback_to": fallback_to,
            "created_at": time.time(),
            "enabled": True,
        }
        self.rules.append(rule)
        self._save_rules()
        logger.info("Added routing rule: %s -> %s", domain_or_ip, target_core)

    def remove_rule(self, domain_or_ip: str) -> bool:
        """Remove a routing rule by domain/IP."""
        for i, rule in enumerate(self.rules):
            if rule["domain_or_ip"] == domain_or_ip:
                self.rules.pop(i)
                self._save_rules()
                logger.info("Removed routing rule: %s", domain_or_ip)
                return True
        logger.warning("No routing rule found for: %s", domain_or_ip)
        return False

    async def health_check(self, core_name: str) -> bool:
        """Perform health check on a VPN core.

        Returns True if the core is healthy/running, False otherwise.
        """
        try:
            # Use Zagros CLI or systemctl to check status
            result = subprocess.run(
                ["systemctl", "is-active", f"zagros-{core_name}"],
                capture_output=True,
                text=True,
                timeout=10,
            )
            is_active = result.stdout.strip() == "active"
            logger.debug("Health check %s: %s", core_name, "pass" if is_active else "fail")
            return is_active
        except Exception as e:
            logger.error("Health check error for %s: %s", core_name, e)
            return False

    async def evaluate_route(
        self, destination: str, source_ip: str = "127.0.0.1"
    ) -> Optional[str]:
        """Evaluate which core should handle the given destination.

        Args:
            destination: Domain name or IP address
            source_ip: Source IP (for IP-based routing)

        Returns:
            Target core name, or None if no rule matches (use direct/internet)
        """
        # Try exact domain match first
        for rule in sorted(self.rules, key=lambda r: r.get("priority", 0), reverse=True):
            # Skip disabled rules
            if not rule.get("enabled", True):
                continue

            domain_or_ip = rule["domain_or_ip"]
            target_core = rule["target_core"]

            # Check domain match
            if self._match_domain(destination, domain_or_ip):
                # Health check if enabled
                if rule.get("health_check", True):
                    healthy = await self.health_check(target_core)
                    if not healthy and rule.get("fallback_to"):
                        # Try fallback
                        healthy = await self.health_check(rule["fallback_to"])
                        if healthy:
                            target_core = rule["fallback_to"]
                        else:
                            logger.warning(
                                "Both %s and fallback %s are unhealthy",
                                target_core,
                                rule["fallback_to"],
                            )
                            continue
                    elif not healthy:
                        # No fallback, skip this rule
                        continue

                logger.info(
                    "Routing %s -> %s (rule priority=%d)",
                    destination,
                    target_core,
                    rule["priority"],
                )
                return target_core

            # Check IP CIDR match (simplified)
            # In production, would use ipaddress module for CIDR matching
            # if self._match_ip(source_ip, domain_or_ip):
            #     return target_core

        # No rule matched - return None means use direct internet
        logger.debug(
            "No routing rule matched for %s, using direct internet", destination
        )
        return None

    @staticmethod
    def _match_domain(destination: str, pattern: str) -> bool:
        """Match a destination domain against a pattern.

        Supports simple wildcard matching (*.example.com).
        """
        import fnmatch

        try:
            return fnmatch.fnmatch(destination.lower(), pattern.lower())
        except Exception:
            return destination.lower() == pattern.lower()

    @staticmethod
    def _match_ip(ip: str, cidr: str) -> bool:
        """Match an IP against a CIDR pattern.

        Simplified - in production use ipaddress module.
        """
        # Basic exact match for now
        return ip == cidr

    # -- Systemd service management --

    def _systemd_service_name(self, core: str) -> str:
        """Get systemd service name for a core."""
        return f"zagros-{core}"

    def get_service_status(self, core: str) -> Optional[str]:
        """Get systemd service status for a core.

        Returns: "active", "inactive", "failed", or None if error
        """
        try:
            result = subprocess.run(
                ["systemctl", "is-active", self._systemd_service_name(core)],
                capture_output=True,
                text=True,
                timeout=10,
            )
            return result.stdout.strip()
        except Exception as e:
            logger.error("Error getting service status: %s", e)
            return None

    async def restart_service(self, core: str) -> bool:
        """Restart a core's systemd service."""
        try:
            subprocess.run(
                ["systemctl", "restart", self._systemd_service_name(core)],
                capture_output=True,
                text=True,
                timeout=15,
            )
            await asyncio.sleep(2)
            return True
        except Exception as e:
            logger.error("Error restarting service %s: %s", core, e)
            return False

    def list_rules(self) -> List[RouteRule]:
        """List all routing rules."""
        return self.rules

    def export_config(self) -> Dict[str, Any]:
        """Export full router configuration."""
        return {
            "rules": self.rules,
            "health_checks": dict(self.health_checks),
            "service_status": dict(self.service_status),
        }

    import_config(self, config: Dict[str, Any]) -> None:
        """Import routing rules from config dict."""
        self.rules = config.get("rules", [])
        self.health_checks = config.get("health_checks", {})
        self._save_rules()
        logger.info("Imported %d routing rules", len(self.rules))


# ---------------------------------------------------------------------------
# CLI entry point for the smart router
# -------------------------------------------------------------------------


async def main():
    """CLI entry point for smart router management."""
    import sys

    router = SmartRouter()

    if len(sys.argv) < 2:
        print("Zagros Smart Router CLI")
        print("Usage:")
        print("  zagros-tunnel rule add <domain/ip> <core> [priority]")
        print("  zagros-tunnel rule remove <domain/ip>")
        print("  zagros-tunnel route <destination>")
        print("  zagros-tunnel list")
        sys.exit(1)

    command = sys.argv[1]

    if command == "rule" and len(sys.argv) >= 5:
        action = sys.argv[3]
        domain = sys.argv[4]
        core = sys.argv[5] if len(sys.argv) > 5 else "amneziewg"
        priority = int(sys.argv[6]) if len(sys.argv) > 6 else 0

        if action == "add":
            router.add_rule(domain, core, priority=priority)
            print(f"Rule added: {domain} -> {core}")
        elif action == "remove":
            router.remove_rule(domain)
            print(f"Rule removed: {domain}")
        else:
            print(f"Unknown rule action: {action}")

    elif command == "route" and len(sys.argv) >= 3:
        destination = sys.argv[2]
        target = await router.evaluate_route(destination)
        if target:
            print(f"Route {destination} -> {target}")
        else:
            print(f"Route {destination} -> direct internet (no matching rule)")

    elif command == "list":
        rules = router.list_rules()
        print(f"Total rules: {len(rules)}")
        for rule in rules:
            print(
                f"  [{rule.get('priority', 0)}] {rule.get('domain_or_ip', '')} -> "
                f"{rule.get('target_core', '')} (enabled: {rule.get('enabled', True}))"
            )

    else:
        print(f"Unknown command: {command}")
        print("Use 'zagros-tunnel' with no args for help")


# Allow running as: python -m app.cores.routing.smart_router
if __name__ == "__main__":
    asyncio.run(main())
