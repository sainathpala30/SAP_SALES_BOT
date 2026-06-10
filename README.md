# Coforge AI – SAP S/4HANA Sales Order Chatbot

An NLP-powered chatbot that lets users create sales orders, check order status, and query material prices using plain English — backed by OpenAI and SAP S/4HANA Public Cloud OData APIs.

---

## Table of Contents

1. [Architecture Overview](#architecture-overview)
2. [Prerequisites](#prerequisites)
3. [Run Locally on Your Laptop](#run-locally-on-your-laptop)
4. [Deploy to SAP BTP Cloud Foundry](#deploy-to-sap-btp-cloud-foundry)
5. [Environment Variables Reference](#environment-variables-reference)
6. [What to Do with the .env File When Deploying to BTP](#what-to-do-with-the-env-file-when-deploying-to-btp)

---

## Architecture Overview

```
User (Browser)
    │
    ▼
Fiori UI5 Frontend  ──►  /chat  ──►  FastAPI Backend (Python)
                                          │
                              ┌───────────┴───────────┐
                              ▼                       ▼
                         OpenAI API           SAP S/4HANA Cloud
                      (NLP / Intent           (OData API via
                       Extraction)            Destination Service)
```

- **Frontend** — SAP UI5 Fiori app served as static files by the backend
- **Backend** — Python FastAPI app (`main.py`) exposing `/chat` and `/health`
- **LLM** — OpenAI `gpt-3.5-turbo-16k` extracts intent and entities from user messages
- **SAP Connection** — On BTP, uses the Destination Service (`S4HANA_CLOUD` destination); locally, uses `.env` credentials directly

---

## Prerequisites

### For Local Development

| Tool | Version | Install |
|------|---------|---------|
| Python | 3.11+ | https://www.python.org/downloads/ |
| Node.js | 18+ | https://nodejs.org/ (only needed to run UI5 dev server) |
| Git | any | https://git-scm.com/ |

### For BTP Deployment

| Tool | Install |
|------|---------|
| CF CLI (Cloud Foundry) | https://github.com/cloudfoundry/cli/releases |
| BTP Trial Account | https://cockpit.btp.cloud.sap |

---

## Run Locally on Your Laptop

### Step 1 — Clone / open the project

```
cd Sales_ChatBot
```

### Step 2 — Create a virtual environment

```bash
# Windows
python -m venv venv
venv\Scripts\activate

# Mac / Linux
python3 -m venv venv
source venv/bin/activate
```

### Step 3 — Install Python dependencies

```bash
pip install -r requirements.txt
```

### Step 4 — Create the .env file

Create a file named `.env` in the `Sales_ChatBot` folder with the following content.
Fill in your own values (see [Environment Variables Reference](#environment-variables-reference)):

```env
# OpenAI
OPENAI_API_KEY=sk-proj-your-openai-key-here
OPENAI_MODEL=gpt-3.5-turbo-16k

# SAP S/4HANA Public Cloud
SAP_BASE_URL=https://your-tenant-api.s4hana.cloud.sap
SAP_CLIENT=100
SAP_USERNAME=your_communication_user
SAP_PASSWORD=your_password

# SAP Org Structure (check in your SAP system)
SAP_SALES_ORG=1710
SAP_DIST_CHANNEL=10
SAP_DIVISION=00
SAP_ORDER_TYPE=OR

# App Settings
LOG_LEVEL=INFO
DEBUG=False
```

> **Never commit .env to Git.** It is already listed in `.cfignore`.

### Step 5 — Start the backend

```bash
python main.py
```

Backend starts at: `http://localhost:8000`
- API docs: `http://localhost:8000/docs`
- Health check: `http://localhost:8000/health`

### Step 6 — Open the Fiori UI (Option A — via backend)

The backend also serves the Fiori UI at:
```
http://localhost:8000/
```
Open this in your browser. The chat connects to `/chat` on the same server.

### Step 6 — Open the Fiori UI (Option B — UI5 dev server with live reload)

```bash
cd fioriapp
npm install
npm start
```

UI5 dev server starts at: `http://localhost:8080`

> The `ui5.yaml` proxies `/chat` calls to `http://localhost:8000`, so both servers must be running.

### Step 7 — Test a chat message

Open the browser and try:
- `create order for customer 17100001 with material FG0512 with quantity 10`
- `check status of order 14`
- `price of material FG0512`

---

## Deploy to SAP BTP Cloud Foundry

### Step 1 — Install CF CLI

Download from: https://github.com/cloudfoundry/cli/releases

Verify:
```bash
cf --version
```

### Step 2 — Log in to BTP Cloud Foundry

```bash
cf login -a https://api.cf.us10-001.hana.ondemand.com \
         -u your-email@example.com \
         -p "your-password"
```

> Replace the API endpoint with your BTP region if different (e.g. `eu10`, `ap10`).

### Step 3 — Target your Org and Space

```bash
cf target -o your-org-name -s dev
```

Example:
```bash
cf target -o 2c67de21trial -s dev
```

### Step 4 — Configure the S4HANA_CLOUD Destination in BTP Cockpit

Before deploying, make sure the `S4HANA_CLOUD` destination exists in your BTP subaccount.

1. Open **BTP Cockpit** → Your Subaccount → **Connectivity** → **Destinations**
2. Click **New Destination** and fill in:

| Field | Value |
|-------|-------|
| Name | `S4HANA_CLOUD` |
| Type | `HTTP` |
| URL | `https://your-tenant-api.s4hana.cloud.sap` |
| Proxy Type | `Internet` |
| Authentication | `BasicAuthentication` |
| User | your SAP communication user |
| Password | your SAP password |

3. Click **Save** and then **Check Connection** to verify it works.

### Step 5 — Create a Destination Service Instance in CF

Check if one already exists:
```bash
cf curl /v3/service_instances
```

If not, create one:
```bash
cf create-service destination lite sap-destination
```

> On trial accounts the plan is `lite`. On productive accounts use `lite` or a paid plan.

### Step 6 — Set Environment Variables in BTP (DO NOT put secrets in manifest.yml)

```bash
cf set-env sap-chatbot OPENAI_API_KEY "sk-proj-your-openai-key-here"
cf set-env sap-chatbot OPENAI_MODEL "gpt-3.5-turbo-16k"
```

SAP org values (verify these match your S/4HANA system):
```bash
cf set-env sap-chatbot SAP_SALES_ORG "1710"
cf set-env sap-chatbot SAP_DIST_CHANNEL "10"
cf set-env sap-chatbot SAP_DIVISION "00"
cf set-env sap-chatbot SAP_ORDER_TYPE "OR"
```

> **SAP_BASE_URL, SAP_USERNAME, SAP_PASSWORD are NOT needed on BTP.**
> The app reads them automatically from the `S4HANA_CLOUD` destination via the Destination Service.

### Step 7 — Deploy the Application

From inside the `Sales_ChatBot` folder:

```bash
cd Sales_ChatBot
cf push
```

This reads `manifest.yml` automatically. The first push takes ~3–5 minutes (downloads Python buildpack and installs packages). Subsequent pushes use cached artifacts and are faster.

### Step 8 — Verify the Deployment

```bash
cf apps
```

You should see:
```
name          requested state   instances   memory   disk   urls
sap-chatbot   started           1/1         512M     2G     sap-chatbot.cfapps.us10-001.hana.ondemand.com
```

Check the health endpoint:
```bash
curl https://sap-chatbot.cfapps.us10-001.hana.ondemand.com/health
# Expected: {"status":"healthy","service":"SAP Sales Order Chatbot"}
```

Open the app in your browser:
```
https://sap-chatbot.cfapps.us10-001.hana.ondemand.com
```

### Step 9 — Check Logs if Something Goes Wrong

```bash
cf logs sap-chatbot --recent
```

---

## What to Do with the .env File When Deploying to BTP

This is the most important thing to understand about the difference between local and BTP deployment.

### Local Development — use .env file

When running locally, the app reads all config from the `.env` file using `python-dotenv`. You need all values: SAP URL, username, password, OpenAI key, etc.

### BTP Deployment — NEVER use .env file

On BTP, **do not upload the .env file** (it is excluded via `.cfignore`). Instead:

| What | Local (.env) | BTP (how to set) |
|------|-------------|------------------|
| `OPENAI_API_KEY` | In `.env` file | `cf set-env sap-chatbot OPENAI_API_KEY "sk-..."` |
| `OPENAI_MODEL` | In `.env` file | `cf set-env sap-chatbot OPENAI_MODEL "gpt-3.5-turbo-16k"` |
| `SAP_BASE_URL` | In `.env` file | **Not needed** — read from `S4HANA_CLOUD` destination |
| `SAP_USERNAME` | In `.env` file | **Not needed** — read from `S4HANA_CLOUD` destination |
| `SAP_PASSWORD` | In `.env` file | **Not needed** — read from `S4HANA_CLOUD` destination |
| `SAP_SALES_ORG` | In `.env` file | In `manifest.yml` env section OR `cf set-env` |
| `SAP_DIST_CHANNEL` | In `.env` file | In `manifest.yml` env section OR `cf set-env` |
| `SAP_DIVISION` | In `.env` file | In `manifest.yml` env section OR `cf set-env` |

### Why is this safe?

On BTP Cloud Foundry, environment variables set via `cf set-env` are:
- Stored encrypted in the CF platform
- Injected into the app container at runtime
- Never visible in source code or git history
- Viewable only by users with CF space developer access

### Golden Rule

```
Local  → secrets live in .env (never commit to git)
BTP    → secrets live in cf set-env or BTP Destination Service
```

---

## Environment Variables Reference

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `OPENAI_API_KEY` | Yes | — | Your OpenAI API key (`sk-proj-...`) |
| `OPENAI_MODEL` | No | `gpt-3.5-turbo` | OpenAI model name |
| `SAP_BASE_URL` | Local only | — | Your S/4HANA Cloud API URL |
| `SAP_CLIENT` | Local only | — | SAP client number (e.g. `100`) |
| `SAP_USERNAME` | Local only | — | SAP communication user |
| `SAP_PASSWORD` | Local only | — | SAP communication user password |
| `SAP_SALES_ORG` | No | `1710` | Sales organization code |
| `SAP_DIST_CHANNEL` | No | `10` | Distribution channel |
| `SAP_DIVISION` | No | `00` | Division |
| `SAP_ORDER_TYPE` | No | `OR` | SAP order type |
| `LOG_LEVEL` | No | `INFO` | Logging level (`DEBUG`, `INFO`, `WARNING`) |

---

## Project Structure

```
Sales_ChatBot/
├── main.py                    # FastAPI app entry point
├── requirements.txt           # Python dependencies
├── manifest.yml               # BTP CF deployment config
├── Procfile                   # CF startup command
├── runtime.txt                # Python version for CF buildpack
├── .cfignore                  # Files excluded from CF upload
├── .env                       # Local secrets (DO NOT commit)
│
├── reuse/
│   ├── chatbot_service.py     # Main chatbot logic / intent routing
│   ├── odata_processor.py     # SAP OData API calls
│   └── nlp_processor.py       # NLP entry point
│
├── utils/
│   ├── config.py              # Configuration (env vars + destination service)
│   ├── auth_utils.py          # SAP Basic Auth + CSRF token handling
│   ├── destination_utils.py   # BTP Destination Service credential lookup
│   ├── openai_utils.py        # OpenAI LLM integration
│   ├── data_utils.py          # Data validation helpers
│   └── logger_utils.py        # Logging setup
│
├── model/
│   └── entities.py            # Pydantic data models
│
└── fioriapp/
    └── webapp/                # SAP UI5 Fiori frontend (served as static files)
        ├── index.html
        ├── Component.js
        ├── manifest.json
        ├── view/Main.view.xml
        └── controller/Main.controller.js
```
