# ARBOR

**AI-assisted maternal emergency coordination for the OpenAI GPT-5.6 Hackathon.**

ARBOR is a live, role-based demonstration of how an AI agent can turn simulated maternal sensor data into an explainable assessment, coordinate a care plan with people and tools, and preserve continuity of care when cloud connectivity is interrupted.

> **Demo only:** ARBOR uses simulated patients, sensors, stakeholders, and registries. It is not a medical device, does not diagnose, and must not be used for real clinical decisions.

## Problem Statement

Maternal emergencies can evolve rapidly while clinicians, caregivers, transport, and cloud services may not be available at the same moment. A useful AI-agent experience must make its reasoning, coordination, human approvals, and offline continuity visible rather than hiding them behind a chatbot.

## Solution Overview

ARBOR combines a live maternal sensor simulator with one of three demo patient contexts. A GPT-5.6-powered clinical decision-support assessment produces structured, explainable output. The agent then plans and executes simulated doctor search, report generation, caregiver approval, and ambulance assignment. During a demo network interruption, local protection continues, events are retained, and a continuity summary is synchronized after recovery.

## Key Features

- Live simulated maternal sensor events persisted to PostgreSQL and broadcast through WebSockets.
- Structured GPT-5.6 clinical decision-support assessment with visible reasoning, evidence, confidence, and recommendation.
- AI-generated action plan with sequential tool execution and adaptive replanning.
- Simulated doctor registry, ambulance registry, report generation, caregiver constraints, and doctor decisions.
- Role-focused dashboards for Mother, Doctor, Caregiver, Ambulance, and Judge views.
- Demo network modes for good, weak, offline, and recovery states.
- Offline continuity: local protection, ordered event capture, synchronization, and a doctor-facing recovery report.

## Architecture Overview

```text
Sensor simulator -> assessment context -> GPT-5.6 assessment -> execution plan
                                                          -> tools and human review
                                                          -> stakeholder dashboards
Network interruption -> local protection -> recovery -> synchronized continuity history
```

The frozen product requirements and implementation blueprint are available in [`docs/`](docs/).

For a complete local and Alibaba Cloud Ubuntu installation guide, including PostgreSQL, Nginx, WebSockets, service startup, health checks, and troubleshooting, see [RUNBOOK.md](RUNBOOK.md).

## Technology Stack

- **Frontend:** React, TypeScript, Vite, Tailwind CSS, TanStack Query, Zustand, Zod, and Vitest.
- **Backend:** FastAPI, SQLAlchemy, Pydantic, Uvicorn, WebSockets, Pytest, Ruff, and Black.
- **Data:** PostgreSQL.
- **AI:** OpenAI GPT-5.6 through an OpenAI-compatible, backend-only client.

## Project Structure

```text
backend/    FastAPI application, persistence, agent workflow, and WebSocket delivery
frontend/   Role-focused dashboards and presentation state
shared/     Shared TypeScript and Python contracts
docs/       Frozen product specifications and implementation architecture
assets/     Static project assets; generated reports are excluded
scripts/    Developer tooling
.github/    Community templates and continuous-integration workflow
```

## Quick Start

### Prerequisites

- Node.js and npm
- Python 3.11 or later and pip
- PostgreSQL

### Configure environment variables

1. Copy [`backend/.env.example`](backend/.env.example) to `backend/.env`.
2. Set `DATABASE_URL`, `OPENAI_API_KEY`, `OPENAI_BASE_URL`, and `OPENAI_MODEL` in `backend/.env` using your own values.
3. Copy [`frontend/.env.example`](frontend/.env.example) to `frontend/.env.local` only if you need non-default local URLs.

Never commit `.env` files or credentials. The root [`.env.example`](.env.example) is a reference-only list of the required release variables.

### Start PostgreSQL

Create an empty PostgreSQL database and user, then use that connection in `backend/.env`.

```sql
CREATE USER carebridge_user WITH PASSWORD 'CHOOSE_A_LOCAL_PASSWORD';
CREATE DATABASE carebridge OWNER carebridge_user;
```

The backend creates its required tables when it starts.

### Start the backend

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --host 127.0.0.1 --port 8000
```

### Start the frontend

```powershell
cd frontend
npm install
npm run dev
```

Open `http://127.0.0.1:5173` after both applications are running.

### Verify the complete application

```powershell
Invoke-RestMethod http://127.0.0.1:8000/health
Invoke-RestMethod http://127.0.0.1:8000/sensor/latest
```

Then select **Mother** and set **Sensor Mode** to **Emergency**. Open the Caregiver, Doctor, Ambulance, and Judge workspaces to follow the same live session.

### Build Shared Contracts and the Frontend

```powershell
cd shared
npm ci
npm run build

cd ../frontend
npm ci
npm run build
```

## Cloud Deployment

Deploy the frontend, backend, and PostgreSQL services to one Alibaba Cloud Ubuntu ECS instance for the hackathon demo. A single instance preserves the live FastAPI/WebSocket session shared by all role workspaces. Follow [RUNBOOK.md](RUNBOOK.md#7-alibaba-cloud-ubuntu-setup) for the exact setup.

Before public deployment, set real credentials only in the server-side `backend/.env`; never expose provider keys or database credentials in the frontend or repository.

## How We Used Codex and GPT-5.6

### Codex

Codex was used as an AI-assisted engineering collaborator during the hackathon build. It helped turn the product specification into implementation tasks, scaffold and validate the React/FastAPI foundation, diagnose runtime failures, add focused tests, and iterate on the live demo workflow.

The team used Codex particularly for:

- Building and validating the sensor → backend → PostgreSQL → WebSocket → dashboard vertical slice.
- Diagnosing WebSocket runtime configuration and local PostgreSQL setup problems.
- Tracing agent-workflow failures such as stale plans, duplicate execution paths, and dashboard state hydration loops.
- Producing repeatable test and deployment instructions.

Codex did not provide clinical authority. Product decisions, simulation boundaries, demo behavior, and final verification remained under human review.

### GPT-5.6

ARBOR uses GPT-5.6 through a backend-only OpenAI-compatible client. It is used only with the currently supplied simulated context; no API key or provider credential is sent to the frontend.

Within the demo, GPT-5.6 is responsible for:

- Returning a structured maternal decision-support assessment: risk level, confidence, summary, reasoning steps, evidence, recommendation, and ordered actions.
- Interpreting caregiver messages into structured constraints and requested actions, such as a maximum fee, doctor gender preference, hospital preference, or ambulance request.
- Supporting understandable, evidence-led updates to the running care plan.

GPT-5.6 does not diagnose, prescribe, access real medical records, contact real hospitals, or make final clinical decisions. The doctor, caregiver, ambulance, and patient data in this project are simulated for demonstration.

## Demo Flow

1. Start an **Emergency** from the Mother workspace.
2. Review the structured assessment and evidence in the Judge workspace.
3. Open Caregiver: the initial offer is Dr Probha, female, BDT 1500, available now.
4. Send `Find a female doctor under 1000 BDT.`
5. Observe the replanned result: Dr Akter, female, BDT 750, available now.
6. Approve the offer and follow the generated report and doctor review.
7. Use the Judge network control to demonstrate weak network, offline protection, recovery, synchronized evidence, and the continuity report.

Read [PROJECT_STORY.md](PROJECT_STORY.md) for the project's motivation, build journey, lessons, and challenges.

## Screenshots

Add final presentation screenshots under `assets/screenshots/` before publishing:

- Mother emergency view
- Judge view showing assessment, plan, and execution trace
- Offline recovery summary
- Doctor continuity report

## Demo Video

Add the public hackathon demo video URL here before submission.

## License

ARBOR is released under the [MIT License](LICENSE).

## Contributors

- [sajid-diucis](https://github.com/sajid-diucis)

## Acknowledgements

- OpenAI GPT-5.6 for the OpenAI-compatible AI provider integration.
- WHO and DGHS guidance referenced by the supplied demo clinical context.
- The open-source React, FastAPI, PostgreSQL, and testing communities.
