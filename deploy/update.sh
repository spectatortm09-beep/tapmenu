#!/usr/bin/env bash
set -euo pipefail

cd /var/www/tapmenu

echo "==> Pulling latest code from GitHub..."
git pull origin main

echo "==> Updating backend dependencies & running migrations..."
cd /var/www/tapmenu/backend
.venv/bin/pip install -r requirements.txt
.venv/bin/python manage.py migrate --noinput
.venv/bin/python manage.py collectstatic --noinput

echo "==> Building frontend..."
cd /var/www/tapmenu/frontend
npm ci
npm run build

echo "==> Restarting TapMenu service..."
systemctl restart tapmenu
systemctl status tapmenu --no-pager

echo "==> Done! Database and media/ were NOT touched."
