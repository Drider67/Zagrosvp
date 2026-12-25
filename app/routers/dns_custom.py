"""Zagrosvp Custom DNS API Router.

Handles DNS over HTTPS (DoH), DNS over TLS (DoT), and Smart DNS configuration.
All services run on alternate ports: DoH (8053), DoT (853), Smart DNS (5353).
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.cores.dns_custom.driver import DNSCustomDriver
from app.db.database import get_db
from app.core.security import get_current_active_user

router = APIRouter(prefix="/dns-custom", tags=["dns-custom"])


@router.get("/config", response_model=dict)
def get_config(db: Session = Depends(get_db), current_user = Depends(get_current_active_user)):
    """Get current Custom DNS configuration."""
    driver = DNSCustomDriver()
    config = driver.get_config()
    return {"status": "success", "config": config}


@router.post("/config", response_model=dict)
def set_config(config: dict, db: Session = Depends(get_db), current_user = Depends(get_current_active_user)):
    """Set Custom DNS configuration."""
    driver = DNSCustomDriver()
    result = driver.set_config(config)
    if result["status"] != "ok":
        raise HTTPException(status_code=400, detail=result.get("error", "Unknown error"))
    return {"status": "ok", "config": config}


@router.post("/domain-rules", response_model=dict)
def add_domain_rule(rule: dict, db: Session = Depends(get_db), current_user = Depends(get_current_active_user)):
    """Add a domain forwarding rule."""
    driver = DNSCustomDriver()
    result = driver.add_domain_rule(rule.get("domain"), rule.get("upstream"))
    if result["status"] != "ok":
        raise HTTPException(status_code=400, detail=result.get("error", "Unknown error"))
    return {"status": "ok"}


@router.delete("/domain-rules", response_model=dict)
def remove_domain_rule(domain: str, db: Session = Depends(get_db), current_user = Depends(get_current_active_user)):
    """Remove a domain forwarding rule."""
    driver = DNSCustomDriver()
    result = driver.remove_domain_rule(domain)
    if result["status"] != "ok":
        raise HTTPException(status_code=400, detail=result.get("error", "Unknown error"))
    return {"status": "ok"}


@router.get("/domain-rules", response_model=dict)
def list_domain_rules(db: Session = Depends(get_db), current_user = Depends(get_current_active_user)):
    """List all domain forwarding rules."""
    driver = DNSCustomDriver()
    rules = driver.list_domain_rules()
    return {"status": "ok", "rules": rules}