"""Zagrosvp DNSTT API Router.

Handles DNS tunnel key management, TUN device setup, and NS record guide generation.
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.cores.drivers.dnstt.driver import DNSTTDriver
from app.db.database import get_db
from app.core.security import get_current_active_user

router = APIRouter(prefix="/dnstt", tags=["dnstt"])


@router.get("/config", response_model=dict)
def get_config(db: Session = Depends(get_db), current_user = Depends(get_current_active_user)):
    """Get current DNSTT configuration."""
    driver = DNSTTDriver()
    config = driver.get_config()
    return {"status": "success", "config": config}


@router.post("/config", response_model=dict)
def set_config(config: dict, db: Session = Depends(get_db), current_user = Depends(get_current_active_user)):
    """Set DNSTT configuration."""
    driver = DNSTTDriver()
    result = driver.set_config(config)
    if result["status"] != "ok":
        raise HTTPException(status_code=400, detail=result.get("error", "Unknown error"))
    return {"status": "ok", "config": config}


@router.post("/manage-keys", response_model=dict)
def manage_keys(action: str = "generate", db: Session = Depends(get_db), current_user = Depends(get_current_active_user)):
    """Manage DNSTT keys: generate, regenerate, or get existing."""
    driver = DNSTTDriver()
    result = driver.manage_keys(action)
    if result["status"] != "ok":
        raise HTTPException(status_code=400, detail=result.get("error", "Unknown error"))
    return {"status": "ok", **result}


@router.get("/ns-guide", response_model=dict)
def get_ns_guide(db: Session = Depends(get_db), current_user = Depends(get_current_active_user)):
    """Get NS record setup guide for DNSTT client configuration."""
    driver = DNSTTDriver()
    guide = driver.get_ns_guide()
    return {"status": "ok", "ns_guide": guide}