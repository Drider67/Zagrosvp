"""Zagrosvp AmneziaWG API Router.

Handles AmneziaWG VPN configuration, peer management, and QR code generation.
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.cores.drivers.amneziawg.driver import AmneziaWGDriver
from app.db.database import get_db
from app.core.security import get_current_active_user

router = APIRouter(prefix="/amneziawg", tags=["amneziawg"])


@router.get("/config", response_model=dict)
def get_config(db: Session = Depends(get_db), current_user = Depends(get_current_active_user)):
    """Get current AmneziaWG configuration."""
    driver = AmneziaWGDriver()
    config = driver.get_config()
    return {"status": "success", "config": config}


@router.post("/config", response_model=dict)
def set_config(config: dict, db: Session = Depends(get_db), current_user = Depends(get_current_active_user)):
    """Set AmneziaWG configuration."""
    driver = AmneziaWGDriver()
    result = driver.set_config(config)
    if result["status"] != "ok":
        raise HTTPException(status_code=400, detail=result.get("error", "Unknown error"))
    return {"status": "ok", "config": config}


@router.post("/add-peer", response_model=dict)
def add_peer(peer_data: dict, db: Session = Depends(get_db), current_user = Depends(get_current_active_user)):
    """Add a new AmneziaWG peer with QR code generation."""
    driver = AmneziaWGDriver()
    result = driver.add_peer(peer_data)
    if result["status"] != "ok":
        raise HTTPException(status_code=400, detail=result.get("error", "Unknown error"))
    return {"status": "ok", "peer": result["peer"]}


@router.post("/remove-peer", response_model=dict)
def remove_peer(peer_name: str, db: Session = Depends(get_db), current_user = Depends(get_current_active_user)):
    """Remove an AmneziaWG peer."""
    driver = AmneziaWGDriver()
    result = driver.remove_peer(peer_name)
    if result["status"] != "ok":
        raise HTTPException(status_code=400, detail=result.get("error", "Unknown error"))
    return {"status": "ok"}


@router.get("/peers", response_model=dict)
def list_peers(db: Session = Depends(get_db), current_user = Depends(get_current_active_user)):
    """List all AmneziaWG peers."""
    driver = AmneziaWGDriver()
    peers = driver.list_peers()
    return {"status": "ok", "peers": peers}