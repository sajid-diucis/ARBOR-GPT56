# API Contract Architecture

## 1. Purpose

Define the transport contract boundaries needed by documented CareBridge capabilities. Endpoint names and event names are versioned interface definitions, not implementation instructions.

## 2. Contract Ownership

| Contract Area | Purpose | Responsibilities | Inputs | Outputs | Dependencies | Failure Handling |
|---|---|---|---|---|---|---|
| Shared DTOs | Cross-boundary consistency | Define request, response, event, and error shapes | Domain data | Typed contracts | Shared package | Invalid shapes are rejected. |
| REST | Snapshot and command access | Retrieve state and submit approved commands | Requests | Responses | Versioned controllers | Typed error responses. |
| WebSocket | Live state delivery | Stream authorized state changes | Domain events | Stream events | Visibility rules | Connection/degraded state. |
| Errors | Safe failure communication | Provide actionable status | Validation/domain errors | Error model | All endpoints | No silent failures. |

## 3. REST Endpoint Groups

| Endpoint Group | Purpose | Inputs | Outputs | Dependencies | Failure Handling |
|---|---|---|---|---|---|
| Sensor Events | Submit simulated observation or symptom input | Patient/event context | Event status | Sensor event module | Validation error or local/offline state. |
| Patient Status | Read current role-filtered state | Patient and role context | Status summary | Role visibility | Restricted/not-found state. |
| Timeline | Read event and decision history | Patient, role, cursor context | Chronological entries | Audit and visibility | Partial/stale state. |
| Cloud Decision | Read routing and health state | Related event/session | Route status | Cloud Decision Manager | Degraded/offline state. |
| Reasoning | Read explanation, retrieval, confidence | Reasoning session | Reasoning view model | AI Engine | Reduced-context/unavailable state. |
| Planning | Read current and historical plan state | Planning session | Plan view model | Planning Engine | Deferred/blocked state. |
| Tool Execution | Read execution timeline | Execution/session context | Timeline view model | Adaptive Tool Calling | Retry/failure/review state. |
| Communication | Read and acknowledge notifications | Recipient and communication context | Delivery/acknowledgement state | Communication Engine | Failed/deferred state. |
| Privacy Payload History | `GET /v1/patients/{patientId}/privacy-payload-history` returns role-filtered safe payload transformation history | Patient, role, timeline context | Safe privacy-pipeline history | Privacy Pipeline, Role-Based Data Visibility | Restricted, unavailable, or validation-blocked state. |
| Human Review Read Model | `GET /v1/patients/{patientId}/human-reviews?status=pending` returns role-filtered pending and current review state | Patient and role context | Pending/current review view model | Human Review, Role-Based Data Visibility | Restricted, unavailable, or no-pending-review state. |
| Human Review Decision | `POST /v1/human-reviews/{reviewId}/decision` submits approve/reject decision | Review decision and rationale | Review outcome | Human Review | Invalid/pending-state error. |
| Offline Queue | Read queue and request synchronization | Queue/sync context | Queue/sync status | Offline Queue | Conflict/deferred state. |
| Demo Controls | Start/reset documented scenarios | Scenario command | Scenario state | Demo control boundary | Invalid scenario/reset failure. |
| Health | Read service readiness | None | Health state | Runtime dependencies | Degraded state. |

## 4. WebSocket and Streaming Events

| Event Channel | Purpose | Inputs | Outputs | Dependencies | Failure Handling |
|---|---|---|---|---|---|
| patient.status | Live current-status updates | Status transition | Role-filtered status event | Sensor events, visibility | Stale timestamp on disconnect. |
| network.intelligence | Network updates | Metric change | Network state event | Edge/network module | Metrics-unavailable event. |
| cloud.decision | Routing updates | Route/execution transition | Cloud decision event | Cloud Decision Manager | Fallback event. |
| memory.retrieval | Retrieval updates | Retrieval transition | Retrieval result event | AI Engine | No-match/failure event. |
| reasoning.sessions | Explanation/confidence updates | Reasoning transition | Reasoning event | AI Engine | Reduced-context event. |
| planning.sessions | Plan updates | Plan/task transition | Planning event | Planning Engine | Blocked/deferred event. |
| tool.executions | Execution updates | Tool lifecycle | Execution event | Adaptive tools | Retry/failure/review event. |
| communications | Notification updates | Delivery/ack transition | Communication event | Communication Engine | Failed/deferred event. |
| privacy.payloads | Live safe payload transformation updates | Privacy-pipeline transition | Role-filtered privacy payload event | Privacy Pipeline, Role-Based Data Visibility | Validation-blocked/restricted event. |
| human.reviews | Live review lifecycle updates | Review requested/decision transition | Role-filtered human-review event | Human Review, Role-Based Data Visibility | Pending/restricted/unavailable event. |
| offline.queue | Queue and sync updates | Queue transition | Queue event | Offline Queue | Sync conflict/error event. |
| audit.timeline | Material history updates | Audited transition | Audit timeline event | Audit Log | Stream reconnect state. |

## 5. Request Models

**Purpose:** Carry validated client commands.

**Responsibilities:** Include only required command data, correlation identity, and role context where visibility/action authorization is needed.

**Inputs:** Sensor event submission, symptom input, acknowledgement, human-review approve/reject, synchronization request, demo scenario command.

**Outputs:** Typed service command.

**Dependencies:** Shared schemas and role-visibility rules.

**Failure Handling:** Invalid, unauthorized, or impossible state transitions return typed errors and produce no partial side effect.

## 6. Response Models

**Purpose:** Return role-filtered, explainable product state.

**Responsibilities:** Provide current status, event history, cloud state, retrieval result, explanation, confidence, plan, execution timeline, communication state, review outcome, privacy state, and queue state as applicable.

**Inputs:** Authorized queries and service outcomes.

**Outputs:** Versioned DTOs with timestamps and correlation identifiers.

**Dependencies:** Backend read models and Role-Based Data Visibility.

**Failure Handling:** Responses identify stale, offline, reduced-context, restricted, deferred, or failed conditions explicitly.

## 7. Error Responses

**Purpose:** Make failures actionable and observable.

**Responsibilities:** Return error code, human-readable message, correlation identifier, retry eligibility, fallback state where relevant, and timestamp.

**Inputs:** Validation, privacy, routing, retrieval, planning, execution, communication, synchronization, and persistence errors.

**Outputs:** Typed error DTO.

**Dependencies:** Shared error contract.

**Failure Handling:** Errors never expose secrets or restricted patient content.

## 8. Versioning Strategy

**Purpose:** Preserve compatibility during hackathon implementation changes.

**Responsibilities:** Use one explicit API version boundary; evolve additively within the same product scope; version stream event schemas alongside REST contracts.

**Inputs:** Contract changes approved by product requirements.

**Outputs:** Stable client/server contract expectations.

**Dependencies:** Shared DTO ownership.

**Failure Handling:** Incompatible clients receive clear version-compatibility error rather than ambiguous data.
