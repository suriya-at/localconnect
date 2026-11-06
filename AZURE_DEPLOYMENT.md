# Deploying LocaConnect to Microsoft Azure

This guide walks you through deploying LocaConnect to **Azure App Service (Linux)** or **Azure Container Apps**, with complete support for Django 5, ASGI / Daphne, Django Channels WebSockets (real-time chat and presence), and PostgreSQL Flexible Server.

---

## 1. Architecture Overview

- **Web Server:** Daphne ASGI (running on port `8000` or `$PORT` assigned by Azure App Service), serving both standard HTTP views and real-time WebSockets (`/ws/chat/` & `/ws/presence/`).
- **Static Assets:** Served via WhiteNoise (`CompressedStaticFilesStorage`) directly through Django/Daphne.
- **Database:** Azure Database for PostgreSQL (Flexible Server) via `DATABASE_URL`, or local persistent SQLite (`db.sqlite3`).
- **Media Uploads:** Stored in `/media/` (or Azure Blob Storage if preferred).
- **Startup Script:** `startup.sh` applies database migrations, runs admin bootstrap (if enabled), runs `collectstatic`, and boots Daphne.

---

## 2. Option A: Azure App Service (Linux Web App) — Recommended

### Step 2.1: Create App Service & PostgreSQL Flexible Server

#### Using Azure CLI:
```bash
# 1. Login to Azure
az login

# 2. Create a Resource Group
az group create --name rg-locaconnect --location eastus

# 3. Create an App Service Plan (B1 Basic or higher required for WebSockets)
az appservice plan create \
  --name plan-locaconnect \
  --resource-group rg-locaconnect \
  --sku B1 \
  --is-linux

# 4. Create the Web App with Python 3.12
az webapp create \
  --resource-group rg-locaconnect \
  --plan plan-locaconnect \
  --name <your-unique-app-name> \
  --runtime "PYTHON:3.12" \
  --startup-file "startup.sh"

# 5. (Optional) Create Azure Database for PostgreSQL Flexible Server
az postgres flexible-server create \
  --resource-group rg-locaconnect \
  --name <your-postgres-server-name> \
  --admin-user locaconnectadmin \
  --admin-password "<your-strong-db-password>" \
  --sku-name Standard_B1ms \
  --tier Burstable \
  --storage-size 32
```

---

### Step 2.2: Configure Application Settings (Environment Variables)

In the **Azure Portal**, navigate to your Web App &rarr; **Settings** &rarr; **Environment variables** (or **Configuration**), and configure the following keys:

| Key | Example Value | Description |
|---|---|---|
| `SCM_DO_BUILD_DURING_DEPLOYMENT` | `true` | Enables automatic Oryx build (`pip install -r requirements.txt`) |
| `SECRET_KEY` | `strong-random-50-character-key` | Django production secret key |
| `DEBUG` | `False` | Must be `False` in production |
| `DATABASE_URL` | `postgresql://locaconnectadmin:pwd@myserver.postgres.database.azure.com:5432/locaconnect?sslmode=require` | PostgreSQL connection string |
| `ALLOWED_HOSTS` | `.azurewebsites.net` | Hostnames allowed (auto-includes your Azure domain) |
| `CSRF_TRUSTED_ORIGINS` | `https://*.azurewebsites.net` | Required for CSRF protection |
| `GOOGLE_MAPS_API_KEY` | `AIzaSy...` | Optional: Google Maps Places API key |
| `BOOTSTRAP_ADMIN_ON_DEPLOY` | `true` | Runs initial admin user provisioning during startup |
| `DJANGO_ADMIN_USERNAME` | `admin` | Initial superuser username |
| `DJANGO_ADMIN_PASSWORD` | `SuperSecureAdmin123!` | Initial superuser password (must meet Django password policy) |

*(Note: After the initial deployment succeeds and you log into `/admin/`, set `BOOTSTRAP_ADMIN_ON_DEPLOY=false`.)*

---

### Step 2.3: Enable WebSockets in Azure App Service

For real-time chat and online presence to work over WebSockets:
1. Go to your Web App in the Azure Portal.
2. Under **Settings**, select **Configuration** &rarr; **General settings**.
3. Set **Web sockets** to **On**.
4. Set **Startup Command** to:
   ```bash
   startup.sh
   ```
5. Click **Save** and restart the Web App.

---

### Step 2.4: Deploy via Git or GitHub Actions

#### Method 1: Using GitHub Actions (Automated CI/CD)
1. Go to your Web App in the Azure Portal &rarr; **Deployment Center**.
2. Download the **Publish Profile** (or copy credentials).
3. In your GitHub repository:
   - Go to **Settings** &rarr; **Secrets and variables** &rarr; **Actions**.
   - Add Secret: `AZURE_WEBAPP_PUBLISH_PROFILE` with the downloaded publish profile XML content.
   - Check `.github/workflows/azure-webapps-python.yml` where `AZURE_WEBAPP_NAME` is configured (default: `localconnect`).
4. Push to `main` branch: GitHub Actions will automatically test, build, and deploy to Azure!

#### Method 2: Direct Deployment via Azure CLI
```bash
az webapp up \
  --resource-group rg-locaconnect \
  --name <your-unique-app-name> \
  --plan plan-locaconnect \
  --runtime "PYTHON:3.12"
```

---

## 3. Option B: Azure Container Apps / Web App for Containers (Docker)

If you prefer containerized deployment:

1. Build and push image to Azure Container Registry (ACR):
```bash
az acr create --resource-group rg-locaconnect --name crlocaconnect --sku Basic --admin-enabled true
az acr build --registry crlocaconnect --image locaconnect:latest .
```

2. Deploy container to Azure Web App:
```bash
az webapp create \
  --resource-group rg-locaconnect \
  --plan plan-locaconnect \
  --name <your-unique-app-name> \
  --deployment-container-image-name crlocaconnect.azurecr.io/locaconnect:latest
```

---

## 4. Diagnostics & Live Logs

To monitor deployment and application runtime:

```bash
# Stream live application logs
az webapp log tail --name <your-app-name> --resource-group rg-locaconnect

# Access the live web SSH terminal
# In Azure Portal: Web App -> Development Tools -> SSH
```

---

## 5. Verification Checklist

- [x] Application loads on `https://<your-app>.azurewebsites.net`
- [x] Static files (CSS, styles, avatars) load cleanly
- [x] User login and registration work with CSRF verification
- [x] People search and skill directory function
- [x] Real-time messaging and online indicators connect over `wss://` WebSockets
- [x] Django Admin panel accessible at `/admin/`
