# CareBridge Architecture Overview

## 1. Purpose

This document translates the frozen product specification into a modular, hackathon-ready architecture. It defines responsibilities and boundaries; it does not add product capabilities.

## 2. High-Level Overview

CareBridge processes simulated patient observations through an edge-first workflow. Local processing provides immediate classification and offline continuity. Cloud-assisted reasoning is used only when the Cloud Decision Manager approves a privacy-safe route. The resulting reasoning, plan, execution, communication, review, and synchronization state is visible to each role according to minimum-necessary data visibility rules.

```mermaid
flowchart LR
  S[Simulated Sensor Event] --> E[Edge Processing]
  E --> C[Cloud Decision Manager]
  C -->|Cloud route| M[Memory Retrieval]
  M --> R[Reasoning and Risk Assessment]
  R --> P[Planning Engine]
  C -->|Offline fallback| P
  P --> T[Adaptive Tool Calling]
  T --> N[Communication Generation]
  N --> H[Human Review when required]
  H --> D[Role-Based Dashboard]
  D --> X[Persistent Event History]
  E --> Q[Offline Queue]
  Q --> X
```

## 3. Complete System Flow

| Stage | Purpose | Responsibilities | Inputs | Outputs | Dependencies | Failure Handling |
|---|---|---|---|---|---|---|
| Sensor event | Start monitored workflow | Produce timestamped simulated observations and optional symptoms | Scenario data, patient input | Sensor event | Demo controls | Invalid events are rejected visibly. |
| Edge processing | Maintain local continuity | Extract features, classify local urgency, filter privacy-sensitive context, queue offline work | Sensor event, connectivity | Local assessment, safe payload, local record | Local cache, privacy pipeline | Retains local state and queues work when cloud is unavailable. |
| Cloud decision | Select safe route | Assess network, API health, payload validity, timeout and retry eligibility | Network state, payload status | Cloud, reduced, retry, or offline route | Edge, network intelligence | Uses bounded retry then offline fallback. |
| AI pipeline | Produce contextual decision support | Retrieve comparable cases, assess risk, explain result, calculate confidence | Safe payload, local assessment, history | Reasoning session, recommendation | Cloud route, memory retrieval | Uses local or reduced-context explanation if retrieval/cloud fails. |
| Planning | Define adaptive action | Set goal, tasks, owner, next action, alternatives | Reasoning, availability, network state | Plan and task states | Reasoning, execution results | Replans on failure, unavailability, or routing change. |
| Execution | Carry out planned simulated actions | Invoke approved tools, record result, retry once, select alternative | Current plan task | Execution timeline, completion state | Planner, communications | Stops infinite retry and exposes failure/deferred state. |
| Communication | Inform roles | Create role-appropriate notification and acknowledgement state | Approved context, recipient role | Communication record | Planning, role visibility | Returns delivery failure to planner. |
| Human review | Control high-impact action | Present recommendation, capture approve/reject, update plan | Recommendation, review request | Review outcome, audit event | Planning, communication | Keeps action pending until review outcome. |
| Dashboard and persistence | Make state observable and durable | Display role-filtered state and retain timeline | All domain events | Dashboard views, audit history | Role visibility, event history | Shows loading, stale, error, offline, and fallback states. |

## 4. Online Flow

1. A simulated event is locally validated and assessed.
2. Privacy Pipeline creates minimum-necessary payload context.
3. Cloud Decision Manager validates connectivity, API health, and payload readiness.
4. Memory Retrieval returns comparable simulated cases when available.
5. Reasoning produces evidence, historical comparison, confidence, and recommended action without diagnosis.
6. Planning Engine creates an ordered plan before any tool action.
7. Adaptive Tool Calling executes the current task and returns each result to the planner.
8. Communication records update the plan; high-impact actions require human review.
9. Role-Based Data Visibility filters dashboard and notification content.
10. Domain transitions are stored in the shared event and audit history.

## 5. Offline Flow

1. Edge detects disconnected or unsuitable cloud state.
2. Local rule assessment and privacy processing continue.
3. Cloud-dependent work, acknowledgements, and event records enter the Offline Queue.
4. Dashboard shows offline mode, queue count, local status, deferred retrieval/reasoning state, and local plan.
5. On reconnect, queued items are validated, synchronized chronologically, deduplicated, and reflected in the persistent timeline.
6. Deferred cloud work may resume only after Cloud Decision Manager validation.

## 6. Layer Responsibilities

| Layer | Purpose | Responsibilities | Inputs | Outputs | Dependencies | Failure Handling |
|---|---|---|---|---|---|---|
| Edge | Fast local safety and continuity | Local assessment, privacy preparation, cache, queue | Events, symptoms, network | Local state, queue items | Sensor simulator | Offline fallback. |
| Cloud Decision | Safe cloud control | Health, payload, routing, retry | Network and payload state | Route decision | Edge, network metrics | Retry once, then fallback. |
| AI | Contextual decision support | Retrieval, reasoning, risk, explanation, confidence | Safe event context | Recommendation | Cloud route | Reduced-context explanation. |
| Planning | Adaptive coordination | Goal, ordering, owner, alternatives | Reasoning and outcomes | Plan tasks | AI, execution | Replan. |
| Execution | Transparent actions | Tool lifecycle and result handling | Current task | Timeline and outcome | Planning | Retry/alternative/defer. |
| Communication | Role-aware notifications | Delivery and acknowledgement tracking | Approved recipient context | Communication state | Plan, visibility rules | Planner receives failure. |
| Dashboard | Role-filtered visibility | Nine panels and user actions | Snapshots and events | Presentation state | All backend read models | Explicit error/offline states. |
| Persistence | Durable truth | Event, session, queue, audit retention | Valid domain transitions | Queryable history | Backend services | Idempotent sync and error status. |

## 7. Edge, Cloud, AI, Dashboard, and Persistence Responsibilities

### 7.1 Edge

**Purpose:** Preserve immediate local assessment, privacy transformation, and offline continuity.

**Responsibilities:** Sensor simulation input, feature extraction, local rules, local cache, compression indicator, encryption preparation, privacy filtering, queueing, synchronization preparation.

**Inputs:** Simulated observations, symptoms, connectivity.

**Outputs:** Local severity, safe payload, queue state, synchronization-ready records.

**Dependencies:** Network Intelligence, Privacy Pipeline.

**Failure Handling:** Local operation continues if cloud functions are unavailable; invalid local input is visible and not synchronized.

### 7.2 Cloud

**Purpose:** Safely route cloud-assisted work.

**Responsibilities:** Connectivity/API validation, route selection, timeout handling, one bounded retry, fallback decision.

**Inputs:** Safe payload, network metrics, health state.

**Outputs:** Route and execution state.

**Dependencies:** Edge output and Network Intelligence.

**Failure Handling:** Offline or degraded routing preserves local plan and deferred state.

### 7.3 AI

**Purpose:** Produce explainable, non-diagnostic contextual recommendations.

**Responsibilities:** Retrieval, comparison, reasoning, risk assessment, confidence evolution, explainability, planning trigger.

**Inputs:** Cloud-safe event, local severity, history result.

**Outputs:** Evidence, reason, historical comparison, confidence, recommended action.

**Dependencies:** Approved cloud route or reduced local context.

**Failure Handling:** Missing history or cloud context is declared visibly; no unsupported conclusion is produced.

### 7.4 Dashboard

**Purpose:** Present understandable, role-appropriate care-coordination state.

**Responsibilities:** Live status, network, cloud, retrieval, reasoning, planning, execution, privacy, event/queue panels; loading and error representation.

**Inputs:** Read models, streaming events, local cache.

**Outputs:** Role-filtered views, acknowledgements, review actions, demo-control actions.

**Dependencies:** API contract, event stream, Role-Based Data Visibility.

**Failure Handling:** Shows stale, unavailable, offline, restricted, and fallback states without hiding last known valid information.

### 7.5 Persistence

**Purpose:** Retain shared durable truth and auditability.

**Responsibilities:** Store events, sessions, plans, executions, communication, offline state, and audit records.

**Inputs:** Valid domain transitions.

**Outputs:** Chronological history and dashboard read models.

**Dependencies:** Backend module ownership and synchronization validation.

**Failure Handling:** Reject invalid transitions, preserve idempotency for queued sync, and return typed failure state.

## 8. Design Principles

- Edge-first and privacy-first.
- Plan before execution.
- Explain every important AI decision without diagnosis.
- One authoritative owner for each state.
- Role visibility is separate from payload privacy and both are mandatory.
- Bounded retries; visible fallback; no silent failure.
- Simple, feature-oriented modules over enterprise-scale abstraction.
- Deterministic scenario behavior and resettable demo state.
