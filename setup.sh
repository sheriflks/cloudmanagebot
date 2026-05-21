#!/bin/bash
# ═══════════════════════════════════════════
# Multi-Cloud Manager Bot - One-Click Setup
# Domain: cloudmanager.eu.cc
# Runs 24/7 with auto-restart
# ═══════════════════════════════════════════
set -e

echo "☁️  Multi-Cloud Manager Bot - Setup"
echo "════════════════════════════════════"
echo ""

# 1. Install dependencies
echo "📦 Installing system dependencies..."
apt-get update -qq && apt-get install -y -qq docker.io docker-compose-plugin nginx certbot python3-certbot-nginx > /dev/null 2>&1 || true
systemctl enable docker --now 2>/dev/null || true

# 2. Bot Token
echo ""
read -p "🤖 Bot Token (dari @BotFather): " BOT_TOKEN
[ -z "$BOT_TOKEN" ] && echo "❌ Token wajib!" && exit 1

# 3. Generate encryption key
echo "🔐 Generating encryption key..."
DB_KEY=$(python3 -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())" 2>/dev/null || (pip3 install cryptography -q && python3 -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"))

# 4. Admin ID
echo ""
read -p "👤 Telegram User ID kamu (optional): " ADMIN_ID

# 5. Write .env
cat > .env << EOF
TELEGRAM_BOT_TOKEN=${BOT_TOKEN}
DB_ENCRYPTION_KEY=${DB_KEY}
WEBAPP_URL=https://cloudmanager.eu.cc
ADMIN_USER_IDS=${ADMIN_ID}
EOF
echo "✅ .env created"

# 6. Build Docker
echo ""
echo "🐳 Building Docker image..."
docker build -t cloud-manager-bot . -q
echo "✅ Image built"

# 7. Install systemd service (24/7)
echo ""
echo "⏰ Installing 24/7 service..."
cat > /etc/systemd/system/cloud-bot.service << 'EOF'
[Unit]
Description=Cloud Manager Telegram Bot
After=network.target docker.service
Requires=docker.service

[Service]
Type=simple
Restart=always
RestartSec=5
WorkingDirectory=/root/cloud-manager-bot
ExecStartPre=-/usr/bin/docker rm -f cloud-bot
ExecStart=/usr/bin/docker run --rm --name cloud-bot --env-file /root/cloud-manager-bot/.env -p 8080:8080 -v /root/cloud-manager-bot/data:/app/data cloud-manager-bot
ExecStop=/usr/bin/docker stop cloud-bot

[Install]
WantedBy=multi-user.target
EOF

systemctl daemon-reload
systemctl enable cloud-bot
systemctl restart cloud-bot
echo "✅ Service installed & started"

# 8. Setup Nginx
echo ""
echo "🌐 Setting up Nginx..."
cat > /etc/nginx/sites-available/cloudmanager.eu.cc << 'EOF'
server {
    listen 80;
    server_name cloudmanager.eu.cc;
    location / {
        proxy_pass http://127.0.0.1:8080;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
EOF
ln -sf /etc/nginx/sites-available/cloudmanager.eu.cc /etc/nginx/sites-enabled/
rm -f /etc/nginx/sites-enabled/default 2>/dev/null || true
nginx -t && systemctl reload nginx
echo "✅ Nginx configured"

# 9. SSL
echo ""
echo "🔒 Getting SSL certificate..."
certbot --nginx -d cloudmanager.eu.cc --non-interactive --agree-tos --register-unsafely-without-email || echo "⚠️  SSL failed - pastikan DNS A record cloudmanager.eu.cc sudah point ke IP server ini"

# Done
echo ""
echo "══════════════════════════════════════════"
echo "✅ SETUP COMPLETE - BOT RUNNING 24/7!"
echo "══════════════════════════════════════════"
echo ""
echo "🌐 WebApp: https://cloudmanager.eu.cc"
echo "🤖 Bot: aktif, ketik /start di Telegram"
echo ""
echo "📋 Commands:"
echo "   Status:  systemctl status cloud-bot"
echo "   Logs:    journalctl -u cloud-bot -f"
echo "   Restart: systemctl restart cloud-bot"
echo ""
echo "📋 SATU LAGI - Set di @BotFather:"
echo "   /setmenubutton → pilih bot"
echo "   URL: https://cloudmanager.eu.cc"
echo "   Title: ☁️ Cloud Manager"
echo "══════════════════════════════════════════"
