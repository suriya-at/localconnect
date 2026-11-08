#!/usr/bin/env bash
set -e

echo "=== Starting LocaConnect on Azure App Service ==="

# Apply database migrations
echo "Applying database migrations..."
python manage.py migrate --noinput

# Provision admin if enabled in environment
if [ "${BOOTSTRAP_ADMIN_ON_DEPLOY,,}" = "true" ]; then
    echo "Running admin provisioning..."
    python manage.py provision_admin || echo "Admin provisioning step finished."
fi

# Collect static files
echo "Collecting static assets..."
python manage.py collectstatic --noinput

# Azure App Service sets $PORT (defaults to 8000)
SERVER_PORT="${PORT:-8000}"
echo "Starting Daphne ASGI server on 0.0.0.0:${SERVER_PORT}..."

# Exec Daphne ASGI server to support both HTTP and WebSockets
exec python -m daphne -b 0.0.0.0 -p "${SERVER_PORT}" locaconnect.asgi:application

