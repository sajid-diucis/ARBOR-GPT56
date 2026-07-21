# Project Structure Architecture

## 1. Purpose

Define a feature-oriented project structure that supports clear ownership, shared contracts, and focused implementation within hackathon scope.

## 2. Top-Level Structure

```text
frontend/
backend/
shared/
docs/
  architecture/
scripts/
assets/
```

## 3. Frontend

| Folder | Purpose | Owner | Dependencies | Failure Handling |
|---|---|---|---|---|
| frontend/pages | Route-level dashboard composition | Frontend | Layouts, features | Route unavailable state. |
| frontend/layouts | Shared page shell | Frontend | Reusable UI | Responsive fallback. |
| frontend/features | Panel-specific UI behavior | Frontend | Contracts, UI primitives | Loading/error/offline states. |
| frontend/components | Reusable presentation components | Frontend | Design tokens | Safe disabled/restricted state. |
| frontend/state | Presentation-only state | Frontend | Features | Never owns backend truth. |
| frontend/services | API and WebSocket transport clients | Frontend | Shared contracts | Transport-state visibility. |
| frontend/types | Frontend-only view types | Frontend | Shared contracts | Compile-time contract mismatch. |
| frontend/assets | Frontend static resources | Frontend | Assets | Missing asset fallback. |

## 4. Backend

| Folder | Purpose | Owner | Dependencies | Failure Handling |
|---|---|---|---|---|
| backend/api | Versioned controllers and transport boundary | Backend | Services, contracts | Typed request errors. |
| backend/features/sensor-events | Event lifecycle ownership | Backend | Repositories | Validation failure. |
| backend/features/cloud-decision-manager | Safe cloud route ownership | Backend | Network/privacy services | Offline fallback. |
| backend/features/network-intelligence | Network-state ownership | Backend | Edge/runtime metrics | Metrics unavailable state. |
| backend/features/memory-retrieval | Historical context ownership | Backend | Simulated history | No-match/failure state. |
| backend/features/ai-reasoning | Reasoning and risk ownership | Backend | Cloud route/retrieval | Reduced-context state. |
| backend/features/explainability | Evidence/confidence ownership | Backend | Reasoning/planning | Missing-context explanation. |
| backend/features/planning | Plan and replan ownership | Backend | Reasoning/execution | Alternative/deferred plan. |
| backend/features/adaptive-tools | Execution timeline ownership | Backend | Planning | Retry/failure state. |
| backend/features/communications | Notification ownership | Backend | Visibility/planning | Delivery failure. |
| backend/features/human-review | Approve/reject workflow ownership | Backend | Planning/audit | Pending review state. |
| backend/features/offline-queue | Queue and reconciliation ownership | Backend | Edge/persistence | Conflict/deferred state. |
| backend/features/audit-log | Material history ownership | Backend | All features | Audit failure visible. |
| backend/features/demo-scenarios | Deterministic scenario control | Backend | All feature states | Reset/scenario error. |
| backend/domain | Cross-feature domain concepts | Backend | Shared contracts | Invalid transition error. |
| backend/services | Service orchestration | Backend | Features/repositories | Typed outcome. |
| backend/repositories | Persistence-only access | Backend | Database | Persistence error. |
| backend/realtime | Event publication and subscriptions | Backend | Contracts/visibility | Stream disconnect state. |
| backend/validation | Boundary/state validation | Backend | Shared schemas | Rejection response. |
| backend/configuration | Runtime settings | Backend | Environment | Startup failure. |

## 5. Shared

| Folder | Purpose | Owner | Dependencies | Failure Handling |
|---|---|---|---|---|
| shared/contracts | API and DTO contracts | Shared | Product/API architecture | Version mismatch error. |
| shared/events | Stream event definitions | Shared | Realtime gateway | Invalid event rejection. |
| shared/models | Shared state/value types | Shared | Frontend/backend | Type validation failure. |
| shared/errors | Typed error definitions | Shared | All boundaries | Safe error serialization. |
| shared/constants | Shared state labels | Shared | Features | Prevent duplicate labels. |
| shared/validation | Shared schema definitions | Shared | API/edge sync | Validation error. |
| shared/utilities | Pure cross-boundary utilities | Shared | Contracts | No business decisions. |

## 6. Documentation

| Folder | Purpose | Owner | Dependencies | Failure Handling |
|---|---|---|---|---|
| docs | Frozen product specifications | Product/architecture owners | Product decisions | Changes require intentional requirement change. |
| docs/architecture | Modular implementation architecture | Architecture owner | Frozen docs | Changes must remain aligned with product scope. |

## 7. Scripts and Assets

| Folder | Purpose | Owner | Dependencies | Failure Handling |
|---|---|---|---|---|
| scripts/demo | Scenario and reset support | Development | Demo controls | Clear scenario failure. |
| scripts/verification | Build and environment checks | Development | Runtime services | Explicit verification failure. |
| scripts/environment | Local environment helpers | Development | Configuration | No secret output. |
| assets/demo-data | Simulated patient/history data | Product/demo owner | Scenario controls | Missing-data error. |
| assets/scenario-data | Deterministic scenario inputs | Product/demo owner | Demo controls | Invalid-scenario error. |
| assets/diagrams | Architecture visuals | Documentation owner | Docs | Non-blocking absence. |
| assets/visual-assets | Static visual resources | Frontend | UI | Safe visual fallback. |

## 8. Structure Rules

**Purpose:** Prevent duplicate ownership and unbounded folder growth.

**Responsibilities:** Keep UI decisions in frontend features, business decisions in backend features/services, persistence access in repositories, and cross-boundary types in shared.

**Inputs:** New implementation work.

**Outputs:** Localized, discoverable modules.

**Dependencies:** ARCHITECTURE.md and module ownership documents.

**Failure Handling:** If a responsibility has no clear owner, implementation must stop and resolve the architecture boundary before adding duplicate logic.
