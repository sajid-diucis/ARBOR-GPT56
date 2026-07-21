# ARBOR Runbook

This guide lets a developer, reviewer, or deployment agent run the complete ARBOR demo: PostgreSQL, the FastAPI/WebSocket backend, and the React frontend.

> Demo-only software. ARBOR uses simulated people, sensors, doctor and ambulance registries. It is not for clinical use.

## 1. What Runs Where

| Component | Purpose | Default local address |
| --- | --- | --- |
| PostgreSQL | Stores simulated sensor events | `127.0.0.1:5432` |
| Backend | FastAPI API, simulator, AI workflow, and WebSockets | `http://127.0.0.1:8000` |
| Frontend | Mother, Caregiver, Doctor, Ambulance, and Judge workspaces | `http://127.0.0.1:5173` |

The backend must be running before opening the frontend. The frontend connects to the backend through HTTP and WebSockets.

## 2. Required Software

- Node.js 20 or later and npm
- Python 3.11 or later and pip
- PostgreSQL 15 or later
- An AI-provider API key compatible with the configured OpenAI client

For Alibaba Cloud Ubuntu deployment, also install Nginx and use an Ubuntu server with public network access.

## 3. Configuration and Secrets

Never commit or share `.env` files. This copy intentionally contains only example files.

### Backend environment

Copy the example, then edit the new file with real values:

```powershell
Copy-Item backend/.env.example backend/.env
```

Required values in `backend/.env`:

```dotenv
APP_ENV=development
APP_HOST=127.0.0.1
APP_PORT=8000
DATABASE_URL=YOUR_POSTGRESQL_CONNECTION_URL
OPENAI_API_KEY=YOUR_PROVIDER_KEY
OPENAI_BASE_URL=https://YOUR_OPENAI_COMPATIBLE_PROVIDER/v1
OPENAI_MODEL=YOUR_MODEL_NAME
```

Use a SQLAlchemy PostgreSQL URL in the form `postgresql+psycopg://USER:PASSWORD@HOST:5432/DATABASE`. For an Ubuntu server, set `APP_HOST=127.0.0.1` when Nginx is used as the public reverse proxy. Do not put API keys in the frontend environment file.

### Frontend environment

For local development, the defaults already target the local backend. Create `frontend/.env.local` only when overriding them:

```dotenv
VITE_API_BASE_URL=http://127.0.0.1:8000
VITE_WS_BASE_URL=ws://127.0.0.1:8000
```

For a public deployment under one HTTPS domain, use that domain for both values:

```dotenv
VITE_API_BASE_URL=https://YOUR_DOMAIN
VITE_WS_BASE_URL=wss://YOUR_DOMAIN
```

## 4. Local Windows Setup

Run each terminal from the repository root: `C:\Users\User\ARBOR-alibaba-deploy`.

### 4.1 Create the PostgreSQL database

Open PowerShell and run:

```powershell
psql -U postgres
```

At the PostgreSQL prompt, run:

```sql
CREATE USER carebridge_user WITH PASSWORD 'CHOOSE_A_STRONG_LOCAL_PASSWORD';
CREATE DATABASE carebridge OWNER carebridge_user;
\q
```

Set `DATABASE_URL` in `backend/.env` to match that user, password, and database.

### 4.2 Install and run the backend

Open Terminal 1:

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
uvicorn app.main:app --host 127.0.0.1 --port 8000
```

The first startup creates the required database tables and begins the simulated sensor stream.

Verify in another terminal:

```powershell
Invoke-RestMethod http://127.0.0.1:8000/health
Invoke-RestMethod http://127.0.0.1:8000/sensor/latest
```

### 4.3 Install and run the frontend

Open Terminal 2:

```powershell
cd frontend
npm install
npm run dev
```

Open [http://127.0.0.1:5173](http://127.0.0.1:5173).

## 5. Local Demo Smoke Test

1. Open the landing page and choose **Mother**.
2. Change **Sensor Mode** to **Emergency**.
3. Open **Caregiver** in another browser tab or navigate there.
4. Confirm the initial doctor offer is **Dr Probha**, female, BDT 1500, available now.
5. Send: `Find a female doctor under 1000 BDT.`
6. Confirm the offer updates to **Dr Akter**, female, BDT 750, available now.
7. Open **Judge** to view the planner and tool timeline.
8. Open **Doctor** to confirm the selected case appears after caregiver approval.

If an old plan is visible after restarting the backend, refresh the browser once. The frontend will load the current backend session; it will not use a completed session as a new emergency.

## 6. Quality Checks

Run these before a demo or deployment:

```powershell
# Backend
cd backend
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m ruff check .
.\.venv\Scripts\python.exe -m black --check .

# Frontend
cd ..\frontend
npm run typecheck
npm run lint
npm run test:run
npm run build
```

## 7. Alibaba Cloud Ubuntu Setup

These commands are for a fresh Ubuntu 22.04/24.04 ECS instance. Run them through SSH as a user with `sudo` access.

### 7.1 Install operating-system dependencies

```bash
sudo apt update
sudo apt install -y git nginx postgresql postgresql-contrib python3 python3-venv python3-pip curl
curl -fsSL https://deb.nodesource.com/setup_20.x | sudo -E bash -
sudo apt install -y nodejs
```

### 7.2 Upload the deployment clone

From Windows, upload the clone with an SSH key already configured on your computer:

```powershell
scp -r C:\Users\User\ARBOR-alibaba-deploy SSH_USER@ECS_PUBLIC_IP:/opt/
```

On the server:

```bash
sudo chown -R $USER:$USER /opt/ARBOR-alibaba-deploy
cd /opt/ARBOR-alibaba-deploy
```

### 7.3 Create the server database

```bash
sudo -u postgres psql
```

Then run:

```sql
CREATE USER carebridge_user WITH PASSWORD 'CHOOSE_A_STRONG_SERVER_PASSWORD';
CREATE DATABASE carebridge OWNER carebridge_user;
\q
```

### 7.4 Configure and install the backend

```bash
cd /opt/ARBOR-alibaba-deploy/backend
cp .env.example .env
python3 -m venv .venv
. .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
```

Edit `backend/.env` with a real database URL and AI-provider values. Keep this file private.

Start a temporary verification process:

```bash
uvicorn app.main:app --host 127.0.0.1 --port 8000
```

In a second SSH terminal:

```bash
curl http://127.0.0.1:8000/health
```

Stop the temporary process after it reports healthy.

### 7.5 Build the frontend

```bash
cd /opt/ARBOR-alibaba-deploy/frontend
cp .env.example .env.local
```

Set the two frontend URLs in `.env.local` to the final HTTPS domain, then run:

```bash
npm install
npm run build
```

### 7.6 Run the backend as a service

Create `/etc/systemd/system/arbor-backend.service`:

```ini
[Unit]
Description=ARBOR FastAPI backend
After=network.target postgresql.service

[Service]
User=YOUR_LINUX_USER
WorkingDirectory=/opt/ARBOR-alibaba-deploy/backend
Environment=PYTHONUNBUFFERED=1
ExecStart=/opt/ARBOR-alibaba-deploy/backend/.venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000
Restart=always
RestartSec=3

[Install]
WantedBy=multi-user.target
```

Replace `YOUR_LINUX_USER`, then enable it:

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now arbor-backend
sudo systemctl status arbor-backend
```

### 7.7 Configure Nginx for the frontend, API, and WebSockets

Create `/etc/nginx/sites-available/arbor`:

```nginx
server {
    listen 80;
    server_name YOUR_DOMAIN_OR_ECS_IP;

    root /opt/ARBOR-alibaba-deploy/frontend/dist;
    index index.html;

    location /ws/ {
        proxy_pass http://127.0.0.1:8000;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_set_header Host $host;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    }

    location ~ ^/(health|sensor|clinical-assessment|cloud-status|agent-runs|offline-mode|api/) {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    }

    location / {
        try_files $uri $uri/ /index.html;
    }
}
```

Enable and verify:

```bash
sudo ln -s /etc/nginx/sites-available/arbor /etc/nginx/sites-enabled/arbor
sudo nginx -t
sudo systemctl restart nginx
```

Open ports `80` and `443` in the Alibaba ECS security group. Use HTTPS before a public demo so browser WebSockets use `wss://`.

## 8. Operations and Troubleshooting

| Symptom | Check |
| --- | --- |
| Frontend says backend disconnected | Confirm `curl http://127.0.0.1:8000/health` works on the server and that frontend URLs match the public domain. |
| WebSocket does not connect | Confirm Nginx has the `/ws/` block with `Upgrade` and `Connection` headers. |
| Backend cannot connect to database | Check `DATABASE_URL`, PostgreSQL service status, database/user existence, and password. |
| AI assessment is unavailable | Confirm the backend-only AI variables are set, valid, and that the provider is reachable. Never put keys in frontend files. |
| Service repeatedly restarts | Run `sudo journalctl -u arbor-backend -n 100 --no-pager`. |
| Frontend shows a previous completed session | Refresh once; then start a new Emergency from Mother workspace. |

Useful server commands:

```bash
sudo systemctl status arbor-backend
sudo journalctl -u arbor-backend -f
sudo systemctl restart arbor-backend
sudo systemctl status postgresql
sudo systemctl status nginx
```

## 9. Handover Checklist

- [ ] Backend `/health` reports database connected.
- [ ] Frontend landing page opens over HTTPS.
- [ ] Sensor stream updates Mother workspace.
- [ ] Caregiver, Doctor, Ambulance, and Judge workspaces update during one emergency.
- [ ] WebSockets remain connected through Nginx.
- [ ] AI key and database password exist only in server-side `.env`.
- [ ] A full Emergency → caregiver constraint → doctor update → approval flow has been tested.
