# Deployment Architecture

## 1. Purpose

Define a simple, repeatable runtime approach for local development and the stated Ubuntu Cloud demo target. It avoids production-scale operational complexity.

## 2. Local Windows Development

**Purpose:** Support fast implementation and deterministic local demonstration.

**Responsibilities:** Run dashboard, backend runtime, persistence service, and simulated scenario support with local configuration.

**Inputs:** Non-secret environment configuration and simulated demo data.

**Outputs:** Reachable local runtime services and health state.

**Dependencies:** Frontend, backend, persistence, shared contracts.

**Failure Handling:** Startup identifies missing configuration or unavailable dependencies clearly; no service claims healthy when degraded.

## 3. Docker

**Purpose:** Provide consistent local and cloud runtime packaging.

**Responsibilities:** Package frontend, backend, and PostgreSQL runtime services; define service connectivity and health readiness.

**Inputs:** Build context and environment configuration.

**Outputs:** Reproducible service environment.

**Dependencies:** Runtime services and health checks.

**Failure Handling:** Service health exposes startup/dependency failure; persistent data remains suitable for demo reset.

## 4. Ubuntu Cloud Deployment

**Purpose:** Host the hackathon demonstration in one manageable environment.

**Responsibilities:** Run the same packaged frontend, backend, persistence, and supporting runtime services on Ubuntu; expose health readiness for demo use.

**Inputs:** Approved build artifacts, environment configuration, simulated data.

**Outputs:** Accessible demonstration environment.

**Dependencies:** Docker runtime, application services, health checks.

**Failure Handling:** Degraded cloud reasoning remains visible and offline/local fallback remains supported; no multi-region or enterprise orchestration is required.

## 5. Environment Variables and Secrets

**Purpose:** Keep runtime configuration separate from code and protect secrets.

**Responsibilities:** Configure runtime environment, service locations, persistence connectivity, timeout/retry behavior, cloud-decision health settings, privacy/encryption settings, and demo mode.

**Inputs:** Environment-specific configuration.

**Outputs:** Validated runtime settings.

**Dependencies:** Configuration validation at startup.

**Failure Handling:** Missing or invalid required configuration fails startup clearly; values and secrets are never displayed in logs, UI, or audit records.

## 6. Runtime Services and Health Checks

| Service | Purpose | Responsibilities | Inputs | Outputs | Dependencies | Failure Handling |
|---|---|---|---|---|---|---|
| Dashboard runtime | Present care state | Serve role-aware UI | Backend/API state | Dashboard | Backend | Shows unavailable/stale state. |
| Backend runtime | Coordinate product workflows | Process commands and publish state | Requests/events | DTOs/stream events | Persistence | Typed failures/fallback. |
| Persistence runtime | Durable shared truth | Store timeline/session/queue records | Valid entities | Queries/history | Backend | Degraded health state. |
| Simulation support | Deterministic scenarios | Supply simulated inputs/control state | Demo command | Scenario transition | Backend | Reset failure visible. |

**Health Check Purpose:** Report readiness for dashboard, backend, persistence, real-time updates, sensor simulation, and cloud-decision dependency state.

**Failure Handling:** Health states distinguish healthy, degraded, unavailable, and offline-fallback conditions.

## 7. Build and Deployment Process

**Purpose:** Keep delivery repeatable for a hackathon.

**Responsibilities:** Build frontend and backend artifacts, validate configuration, start runtime services in dependency order, verify health, and load/reset simulated baseline.

**Inputs:** Source revision, configuration, demo data.

**Outputs:** Verified runnable environment.

**Dependencies:** Local or Docker runtime and health checks.

**Failure Handling:** Deployment stops on failed build, invalid configuration, or unhealthy required service; failures are reported rather than masked.
