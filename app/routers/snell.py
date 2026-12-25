"""Zagrosvp Snell API Router.

Handles Snell relay configuration, PSK management, and obfuscation settings.
Strictly standard snell-server config: listen, psk, ipv6, obfs (off/http/tls).
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.cores.drivers.snell.driver import SnellDriver
from app.db.database import get_db
from app.core.security import get_current_active_user

router = APIRouter(prefix="/snell", tags=["snell"])


@router.get("/config", response_model=dict)
def get_config(db: Session = Depends(get_db), current_user = Depends(get_current_active_user)):
    """Get current Snell configuration."""
    driver = SnellDriver()
    config = driver.get_config()
    return {"status": "success", "config": config}


@router.post("/config", response_model=dict)
def set_config(config: dict, db: Session = Depends(get_db), current_user = Depends(get_current_active_user)):
    """Set Snell configuration."""
    driver = SnellDriver()
    result = driver.set_config(config)
    if result["status"] != "ok":
        raise HTTPException(status_code=400, detail=result.get("error", "Unknown error"))
    return {"status": "ok", "config": config}


@router.post("/set-psk", response_model=dict)
def set_psk(psk_data: dict, db: Session = Depends(get_db), current_user = Depends(get_current_active_user)):
    """Set/rotate the Snell PSK."""
    driver = SnellDriver()
    result = driver.set_psk(psk_data.get("psk", ""))
    if result["status"] != "ok":
        raise HTTPException(status_code=400, detail=result.get("error", "Unknown error"))
    return {"status": "ok", "psk": result.get("psk")}


@router.get("/get-psk", response_model=dict)
def get_psk(db: Session = Depends(get_db), current_user = Depends(get_current_active_user)):
    """Get the current Snell PSK."""
    driver = SnellDriver()
    psk = driver.get_psk()
    return {"status": "ok", "psk": psk}


@router.post("/rotate-psk", response_model=dict)
def rotate_psk(db: Session = Depends(get_db), current_user = Depends(get_current_active_user)):
    """Rotate the Snell PSK to a new random value."""
    driver = SnellDriver()
    result = driver.rotate_psk()
    if result["status"] != "ok":
        raise HTTPException(status_code=400, detail=result.get("error", "Unknown error"))
    return {"status": "ok", "new_psk": result.get("new_psk")}


@router.get("/peers", response_model=dict)
def list_peers(db: Session = Depends(get_db), current_user = Depends(get_current_active_user)):
    """List Snell connected peers."""
    driver = SnellDriver()
    peers = driver.list_peers()
    return {"status": "ok", "peers": peers}