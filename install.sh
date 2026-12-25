#!/bin/bash
# ==============================================================================
# Zagrosvp - Full Bournie Install (No Docker, venv + systemd)
# Installs directly from Drider67/Zagrosvp fork
# ==============================================================================
set -euo pipefail

# ==============================================================================
# Configuration
# ==============================================================================
REPO="https://github.com/Drider67/Zagrosvp.git"
INSTALL_DIR="/opt/zagros"
VENV_DIR="$INSTALL_DIR/venv"
PANEL_DIR="$INSTALL_DIR/app"
NGINX_CONF="/etc/nginx/conf.d/zagros.conf"

# ==============================================================================
# 1. Create Python venv
# ==============================================================================
echo "=== Step 1: Creating Python venv ==="
python3 -m venv "$VENV_DIR"
source "$VENV_DIR/bin/activate"

# ==============================================================================
# 2. Clone Zagrosvp panel from fork
# ==============================================================================
echo "=== Step 2: Cloning Zagrosvp panel ==="
if [ ! -d "$PANEL_DIR" ]; then
    git clone "$REPO" "$PANEL_DIR"
else
    echo "Updating Zagrosvp..."
    cd "$PANEL_DIR" && git pull origin feat/custom-cores 2>/dev/null || \
      cd "$PANEL_DIR" && git pull origin main 2>/dev/null || true
fi
cd "$PANEL_DIR"

# ==============================================================================
# 3. Install Python dependencies
# ==============================================================================
echo "=== Step 3: Installing Python dependencies ==="
pip install --upgrade pip
pip install -r requirements.txt

# ==============================================================================
# 4. Configure .env (non-interactive defaults + operator prompts)
# ==============================================================================
echo "=== Step 4: Configuring .env ==="
if [ ! -f .env ]; then
    cp .env.example .env
fi

# Set required defaults
if ! grep -q "^ZAGROS_SECRET_KEY=" .env; then
    echo "ZAGROS_SECRET_KEY=$(openssl rand -hex 32)" >> .env
fi
if ! grep -q "^DATABASE_URL=" .env; then
    echo "DATABASE_URL=sqlite:///zagros.db" >> .env
fi
if ! grep -q "^UVICORN_HOST=" .env; then
    echo "UVICORN_HOST=127.0.0.1" >> .env
fi
if ! grep -q "^UVICORN_PORT=" .env; then
    echo "UVICORN_PORT=8000" >> .env
fi

echo ".env configured. Review and edit if needed."
read -p "Press Enter to continue after reviewing .env..."

# ==============================================================================
# 5. Run Alembic migration
# ==============================================================================
echo "=== Step 5: Running database migration ==="
"$VENV_DIR/bin/python" -m alembic upgrade head

# ==============================================================================
# 6. Install systemd services
# ==============================================================================
echo "=== Step 6: Installing systemd services ==="

# 6.1 Main panel service
cat > /etc/systemd/system/zagros-panel.service <<'UNIT_EOF'
[Unit]
Description=Zagros VPN Panel
After=network.target systemd-resolved.service
Wants=systemd-resolved.service
Before=nginx.service

[Service]
Type=workingdirectory=/opt/zagros/app
EnvironmentFile=/opt/zagros/.env
ExecStart=/opt/zagros/venv/bin/python -m uvicorn main:app --host 127.0.0.1 --port 8000
NoNewPrivileges=true
ProtectSystem=strict
PrivateTmp=true
AmbientCapabilities=CAP_NET_BIND_SERVICE
Restart=on-failure

[Install]
WantedBy=multi-user.target
UNIT_EOF

# 6.2 AmneziaWG service
cat > /etc/systemd/system/zagros-amneziawg.service <<'UNIT_EOF'
[Unit]
Description=AmneziaWG VPN Core
After=network.target

[Service]
Type=workingdirectory=/opt/zagros
EnvironmentFile=/opt/zagros/.env
ExecStart=/opt/zagros/venv/bin/python -m app.cores.drivers.amneziawg.driver --config /opt/zagros/.config/amneziawg/config.json --start
Restart=on-failure
AmbientCapabilities=CAP_NET_BIND_SERVICE

[Install]
WantedBy=multi-user.target
UNIT_EOF

# 6.3 Create AmneziaWG config directory
mkdir -p /opt/zagros/.config/amneziawg
mkdir -p /etc/zagros/amneziawg

# 6.4 Snell service
cat > /etc/systemd/system/zagros-snell.service <<'UNIT_EOF'
[Unit]
Description=Snell Relay Core
After=network.target

[Service]
Type=workingdirectory=/opt/zagros
EnvironmentFile=/opt/zagros/.env
ExecStart=/opt/zagros/venv/bin/python -m app.cores.drivers.snell.driver --config /opt/zagros/.config/snell/config.json --start
Restart=on-failure
AmbientCapabilities=CAP_NET_BIND_SERVICE

[Install]
WantedBy=multi-user.target
UNIT_EOF

# 6.4 DNSTT service
cat > /etc/systemd/system/zagros-dnstt.service <<'UNIT_EOF'
[Unit]
Description=DNSTT DNS Tunnel
After=network.target
Wants=systemd-resolved.service

[Service]
Type=simple
WorkingDirectory=/opt/zagros
ExecStart=/opt/zagros/venv/bin/python -m dnstt-server \
    --listen-addr 0.0.0.0:5353 \
    --privkey /opt/zagros/.config/dnstt/privkey.pem \
    --public-key /opt/zagros/.config/dnstt/pubkey.pem \
    --udp
ExecStartPost=/opt/zagros/venv/bin/python -c "
import asyncio
from app.cores.drivers.dnstt.driver import _create_tun_device
asyncio.run(_create_tun_device('dnstt0'))
"

[Install]
WantedBy=multi-user.target
UNIT_EOF

# 6.5 Smart tunneling service (placeholder/stub - to be plugged in later)
cat > /etc/systemd/system/zagros-tunnel.service <<'UNIT_EOF'
[Unit]
Description=Zagros Smart Tunnel Routing
After=network.target

[Service]
Type=simple
WorkingDirectory=/opt/zagros
EnvironmentFile=/opt/zagros/.env
ExecStart=/opt/zagros/venv/bin/python -c "import time; print('Zagros Smart Tunnel placeholder - plug in orchestrator later'); while true; do sleep 3600; done"
Restart=on-failure
AmbientCapabilities=CAP_NET_BIND_SERVICE

[Install]
WantedBy=multi-user.target
UNIT_EOF

# 6.6 DNS custom service (DoH/DoT/Smart DNS)
cat > /etc/systemd/system/zagros-dns.service <<'UNIT_EOF'
[Unit]
Description=Zagros Custom DNS (DoH/DoT/Smart DNS)
After=network.target

[Service]
Type=simple
WorkingDirectory=/opt/zagros
EnvironmentFile=/opt/zagros/.env
ExecStart=/opt/zagros/venv/bin/python -m app.cores.dns_custom.server --config /opt/zagros/.config/dns_custom.json
Restart=on-failure
AmbientCapabilities=CAP_NET_BIND_SERVICE

[Install]
WantedBy=multi-user.target
UNIT_EOF

# 6.7 Nginx reverse proxy service
cat > /etc/systemd/system/zagros-nginx.service <<'UNIT_EOF'
[Unit]
Description=Zagros Nginx Reverse Proxy
After=network.target zagros-panel.service
Wants=zagros-panel.service

[Service]
Type=none
ExecStartPre=/usr/sbin/nginx -t -c /etc/nginx/nginx.conf
ExecStart=/usr/sbin/nginx -c /etc/nginx/nginx.conf
Reload=kill -HUP $(cat /run/nginx.pid 2>/dev/null)

[Install]
WantedBy=multi-user.target
UNIT_EOF

# 6.8 Create Nginx config if not exists
if [ ! -f "$NGINX_CONF" ]; then
    cat > "$NGINX_CONF" <<'NGINX_EOF'
server {
    listen 443 ssl http2;
    listen [::]:443 ssl http2;

    ssl_certificate     /etc/letsencrypt/live/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/privkey.pem;

    server_name _;

    # Reverse proxy to panel
    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;

        # Security headers
        add_header X-Frame-Options "SAMEORIGIN" always;
        add_header X-XSS-Protection "1; mode=block" always;
        add_header X-Content-Type-Options "nosniff" always;
        add_header Strict-Transport-Security "max-age=31536000; includeSubDomains" always;
    }

    # Fake site fallback (if no subscription active)
    location /fallback {
        root /opt/zagros/assets/fallback;
        try_files $uri $uri/ /index.html;
    }
}
NGINX_EOF
fi

# ==============================================================================
# 7. Port 53 forwarding iptables rules
# ==============================================================================
# Redirect external DNS traffic (port 53 UDP/TCP) to DNSTT/Smart DNS on port 5353
# This avoids collision with systemd-resolved which uses 127.0.0.1:11 (virtual interface)
# Loopback traffic (127.0.0.1) is excluded to preserve systemd-resolved functionality

iptables -t nat -A PREROUTING -p udp --dport 53 -j REDIRECT --to-port 5353 2>/dev/null || \
    echo "Note: iptables redirect for UDP port 53 (may need CAP_NET_ADMIN)"
iptables -t nat -A PREROUTING -p tcp --dport 53 -j REDIRECT --to-port 5353 2>/dev/null || \
    echo "Note: iptables redirect for TCP port 53 (may need CAP_NET_ADMIN)"

# Allow loopback to bypass redirect (preserves systemd-resolved)
iptables -A INPUT -i lo -p udp --dport 53 -j ACCEPT 2>/dev/null || true
iptables -A OUTPUT -o lo -p udp --dport 53 -j ACCEPT 2>/dev/null || true

# Save iptables rules for persistence across reboots
iptables-save > /etc/iptables/rules.v4 2>/dev/null || \
    echo "Note: Could not save iptables rules persistently"

# ==============================================================================
# 8. Enable and start services
# ==============================================================================
echo "=== Step 7: Enabling services ==="
systemctl daemon-reload

# Enable all services
for svc in zagros-panel zagros-amneziawg zagros-snell zagros-dnstt zagros-tunnel zagros-dns zagros-nginx; do
    systemctl enable --now "$svc" 2>/dev/null || echo "Warning: $svc could not be enabled/started"
done

# ==============================================================================
# 9. Post-install verification
# ==============================================================================
echo "=== Step 8: Verification ==="
echo "Panel URL: http://$(hostname -I | awk '{print $1}'):$UVICORN_PORT"
echo "Dashboard: http://$(hostname -I | awk '{print $1}'):$UVICORN_PORT/dashboard/"
echo ""
echo "DNS Port Forwarding Verification:"
echo "  - iptables rules redirect external port 53 UDP/TCP to port 5353"
echo "  - DNSTT service should be active on port 5353"
echo "  - systemd-resolved uses virtual interface 127.0.0.1:11 (untouched)"
echo "  - DoH on port 8053, DoT on port 853, Smart DNS on port 5353"
echo ""
echo "Core Services Status:"
for svc in zagros-panel zagros-amneziawg zagros-snell zagros-dnstt zagros-tunnel zagros-dns zagros-nginx; do
    result=$(systemctl is-active "$svc" 2>/dev/null)
    echo "  $svc: $result"
done
echo ""
echo "AmneziaWG Config Directory:"
echo "  - /opt/zagros/.config/amneziawg/ (working config)"
echo "  - /etc/zagros/amneziawg/ (persistent config)"
echo ""
echo "=== Zagrosvp installation complete ==="
echo "Review status: systemctl status zagros-panel"
echo "Review all services: systemctl list-units 'zagros-*' --type=service"
echo "Test DNS: dnstt-client or send UDP packet to port 5353"