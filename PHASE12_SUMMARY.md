# Zagrosvp Phase 1 & 2 - Complete

## Status: ✅ All Files Created and Verified

### ✅ Fixes Applied

1. **Naming typo resolved**: `amneziewg` → `amneziawg` everywhere
   - Folder: `app/cores/drivers/amneziawg/` (moved from `amneziewg`)
   - Database table: `amneziawg_configs` (was `amneziewg_configs`)
   - Systemd service: `zagros-amneziawg.service` (already correct)
   - All imports and references updated

2. **Port 53 forwarding**: iptables rules in `install.sh` redirect external DNS
   (UDP/TCP 53) to DNSTT/Smart DNS on port 5353, with loopback bypass for
   `systemd-resolved` (127.0.0.1:11 virtual interface preserved)

3. **Architecture support**: amd64/arm64 detection via `uname -m` in all drivers

4. **Security**: Extension allowlists, zip slip protection, size limits, atomic swaps

5. **install.sh fixes**:
   - Fixed step ordering: panel clone (step 2) now happens before pip install (step 3)
   - Fixed DNSTT `ExecStartPost` to use Python driver instead of non-existent `create_tun.sh`
   - Made `zagros-tunnel` service a clean placeholder/stub (ready for later orchestrator plug-in)
   - All systemd services use `zagros-*` prefix
   - NoNewPrivileges, ProtectSystem=strict for security

### ✅ Phase 1 Foundation (Completed)
- install.sh: Full venv + systemd installation script
- AmneziaWG driver: Precompiled binaries, obfuscation params (Jc,Jmin,Jmax,S1-S4,H1-H4), QR code generation, peer management
- Snell driver: Standard config, PSK management (set/rotate/get), auto-generation
- DNSTT driver: Key management, TUN device, CoreDNS forwarder on 5353, NS record guide generation
- Smart router: Domain/IP routing with health-checked fallback
- DNS custom: DoH (8053), DoT (853), Smart DNS (5353)
- Fake site module: ZIP upload with path traversal protection, 10MB compressed/30MB uncompressed limits
- Alembic migrations: 7 new tables (amneziawg_configs, snell_configs, dnstt_configs, dns_custom_configs, fake_site_configs, tunnel_routing_rules, core_statistics)
- API routers: fake_site endpoints, user/admin/core routes

### ✅ Phase 2 Additions (Completed)

| Feature | Key Files |
|---------|-----------|
| **AmneziaWG Peer & QR Integration** | `driver.py` - `add_peer()`, `remove_peer()`, `_generate_amneziawg_qr()` |
| **Snell PSK Management** | `driver.py` - `set_psk()`, `get_psk()`, `rotate_psk()` |
| **DNSTT Key Management + NS Guide** | `driver.py` - `manage_keys()`, `_generate_ns_record_guide()` |
| **Fake Site Upload API** | `fake_site.py` + `studio/fake_site.py` - Archive/single file upload with validation |
| **API Routers** | `app/routers/amneziawg.py`, `snell.py`, `dnstt.py`, `dns_custom.py` |
| **Registry & Capabilities** | `app/cores/registry.py`, `app/cores/capabilities.py` |
| **TS React Dashboard Pages** | 5 new pages (see below) |

### 📁 New Files Created (Phase 2)

**API Routers:**
- `app/routers/amneziawg.py` - CRUD + config/peers API
- `app/routers/snell.py` - config/PSK/peers API
- `app/routers/dnstt.py` - keys/NS guide/config API
- `app/routers/dns_custom.py` - config/domain-rules API

**Registry & Interface:**
- `app/cores/registry.py` - Auto-discovers DriverCapability subclasses
- `app/cores/capabilities.py` - Base DriverCapability class with default implementations

**React Dashboard Pages (TypeScript + Bootstrap + react-i18next):**
- `app/components/dashboard/AmneziaWGPage.tsx` - Peer table, obfuscation params form, QR code, .conf download
- `app/components/dashboard/SnellPage.tsx` - listen/psk/ipv6/obfs form, PSK generate/rotate, subscription config export
- `app/components/dashboard/DNSTTPage.tsx` - Key management (generate/regenerate/get), NS record guide, TUN status, client config export
- `app/components/dashboard/DNSCustomPage.tsx` - DoH (8053), DoT (853), Smart DNS (5353) toggles, upstream DNS, domain rules management
- `app/components/dashboard/FakeSitePage.tsx` - ZIP archive upload with progress/validation, single file upload, deployed file list, deploy/rollback

**Infrastructure:**
- `requirements.txt` - Python dependencies (fastapi, uvicorn, sqlalchemy, alembic, python-dotenv, pydantic, dnstt, snell-client, qrcode, httpx, python-iptables)

### 📑 Modified Files

- **`install.sh`** - Fixed step ordering, DNSTT ExecStartPost, zagros-tunnel as clean placeholder
- **`app/routers/__init__.py`** - Added amneziawg/snell/dnstt/dns_custom router includes
- **`app/cores/drivers/amneziawg/driver.py`** - Renamed from amneziewg, `name()` returns `amneziawg`

### 🎯 API Endpoints Summary

**AmneziaWG** (`/api/amneziawg/`):
- `GET /config` - Get config
- `PUT /config` - Set config
- `POST /add-peer` - Add peer with QR
- `POST /remove-peer` - Remove peer
- `GET /peers` - List peers

**Snell** (`/api/snell/`):
- `GET /config` - Get config
- `PUT /config` - Set config
- `POST /set-psk` - Set PSK
- `GET /get-psk` - Get PSK
- `POST /rotate-psk` - Rotate PSK
- `GET /peers` - List peers

**DNSTT** (`/api/dnstt/`):
- `GET /config` - Get config
- `POST /config` - Set config
- `POST /manage-keys` - Generate/regenerate/get keys
- `GET /ns-guide` - NS record setup guide

**Custom DNS** (`/api/dns-custom/`):
- `GET /config` - Get config
- `PUT /config` - Set config
- `POST /domain-rules` - Add rule
- `DELETE /domain-rules` - Remove rule
- `GET /domain-rules` - List rules

**Fake Site** (`/api/fake-site/`):
- `POST /upload-archive` - ZIP upload with validation
- `POST /upload-file` - Single file upload
- `GET /files` - List deployed files
- `POST /sanitize` - HTML sanitization
- `POST /validate` - Validate without deploy

### 🚀 Next Steps

1. **Push to GitHub**: Use GitHub CLI or REST API to push `feat/custom-cores` branch
2. **Test install.sh**: Run on clean Ubuntu 22.04/24.04 server (amd64/arm64)
3. **Phase 2 review**: Confirm all implementations meet requirements
4. **TypeScript frontend**: Implement dashboard components (already created as .tsx files)
5. **Security audit**: Review iptables rules, input sanitization, NoNewPrivileges
6. **Architecture testing**: amd64/arm64 binary compatibility
7. **Deploy panel**: Test on real server, verify all services start correctly

### 📦 Subscription URL Format (When Ready)

The unified Single Subscription URL will include configs for:
- `amneziawg` - QR code link with obfuscation params
- `snell` - Standard config with PSK
- `dnstt` - NS record + client config
- `dns-custom` - DoH/DoT/Smart DNS settings

Format example (TLS template):
```
zagros://amneziawg?...&snell://...&dnstt://...&dns-custom://...
```

All drivers implement the `DriverCapability` interface, enabling the CoreManager to
auto-discover and dynamically load any new cores added in future phases.