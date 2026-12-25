"""Zagrosvp API Router Package.

FastAPI router that includes all application API routers.
This module is auto-included by main.py via:
    from app.routers import api_router
    app.include_router(api_router)
"""

from fastapi import APIRouter

# Create the main API router
api_router = APIRouter()

# Include all sub-routers
from app.routers import user, admin, system, core, home, node_compat, user_template, fake_site

# Register all sub-routers with the main API router
api_router.include_router(user.router, prefix="/user", tags=["user"])
api_router.include_router(admin.router, prefix="/admin", tags=["admin"])
api_router.include_router(system.router, prefix="/system", tags=["system"])
api_router.include_router(core.router, prefix="/core", tags=["core"])
api_router.include_router(home.router, prefix="/", tags=["home"])
api_router.include_router(node_compat.router, prefix="/node", tags=["node-compat"])
api_router.include_router(user_template.router, prefix="/template", tags=["user-template"])
api_router.include_router(fake_site.router, prefix="/studio", tags=["fake-site"])
api_router.include_router(amneziawg.router, prefix="/amneziawg", tags=["amneziawg"])
api_router.include_router(snell.router, prefix="/snell", tags=["snell"])
api_router.include_router(dnstt.router, prefix="/dnstt", tags=["dnstt"])
api_router.include_router(dns_custom.router, prefix="/dns-custom", tags=["dns-custom"])
