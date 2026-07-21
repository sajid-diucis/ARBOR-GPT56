# Database Architecture

## 1. Purpose

Define durable entities and ownership required for CareBridge timelines, coordination, privacy-aware visibility, and offline reconciliation. This document defines no SQL implementation.

## 2. Entity Model

| Entity | Purpose | Responsibilities | Inputs | Outputs | Dependencies | Failure Handling |
|---|---|---|---|---|---|---|
| Patient | Simulated monitored-person context | Own event history and configured care context | Demo patient context | Patient reference | Role visibility | Missing context yields restricted/not-found state. |
| SensorEvent | One simulated observation | Retain observations, symptom input, local severity | Event input | Event record | Patient | Invalid events are rejected. |
| ReasoningSession | One decision-support lifecycle | Link evidence, risk, confidence, action | Sensor event/context | Reasoning state | Retrieval | Reduced-context status retained. |
| MemoryRetrieval | Historical-context result | Retain count, comparisons, status | Retrieval request | Retrieval record | Reasoning session | No-match/failure state retained. |
| PlanningSession | Adaptive plan lifecycle | Retain goal, tasks, owners, alternatives | Reasoning result | Plan state | Reasoning, execution | Blocked/deferred state retained. |
| ToolExecution | One planned action attempt | Retain tool/result/retry/completion | Plan task | Execution record | Planning session | Failure and retry retained. |
| CommunicationLog | Notification lifecycle | Retain recipient, delivery, acknowledgement | Planned communication | Communication state | Plan, visibility | Deferred/failure retained. |
| HumanReview | High-impact review decision | Retain recommendation, approve/reject, rationale | Review request | Review outcome | Planning | Pending/rejected state retained. |
| OfflineQueue | Deferred local work | Retain ordering, sync status, idempotency identity | Local item | Queue/sync state | Event or action source | Conflict/failure retained. |
| AuditLog | Immutable material history | Record state transitions and actor role | Domain transition | Auditable timeline | All entities | Audit failure is surfaced. |

## 3. Relationships and Ownership

```mermaid
erDiagram
  PATIENT ||--o{ SENSOR_EVENT : owns
  SENSOR_EVENT ||--o| REASONING_SESSION : starts
  REASONING_SESSION ||--o| MEMORY_RETRIEVAL : includes
  REASONING_SESSION ||--o| PLANNING_SESSION : triggers
  PLANNING_SESSION ||--o{ TOOL_EXECUTION : executes
  PLANNING_SESSION ||--o{ COMMUNICATION_LOG : creates
  PLANNING_SESSION ||--o{ HUMAN_REVIEW : requests
  PATIENT ||--o{ OFFLINE_QUEUE : queues
  SENSOR_EVENT ||--o{ AUDIT_LOG : records
```

**Purpose:** Preserve one authoritative relationship chain from event to decision and action.

**Responsibilities:** Patient owns simulated care context; each session owns its child records; AuditLog references material transitions without becoming a decision owner.

**Inputs:** Valid service transitions.

**Outputs:** Queryable current and historical state.

**Dependencies:** Service ownership and role-filtered read models.

**Failure Handling:** Invalid parent/child relationships or unauthorized visibility queries return typed failure states.

## 4. Indexes and Query Paths

**Purpose:** Keep hackathon dashboard and synchronization reads responsive.

**Responsibilities:** Support lookup by patient, event/session identity, chronological timestamp, queue status, correlation identity, and audit reference.

**Inputs:** Query patterns from status, timeline, plan, execution, communication, review, and synchronization views.

**Outputs:** Efficient read paths for current state and chronological history.

**Dependencies:** Entity identifiers and timestamped domain transitions.

**Failure Handling:** If a query is unavailable, return clear loading/error/stale response; do not fabricate history.

## 5. Retention Policy

**Purpose:** Keep only simulated hackathon data needed for demonstration and reset.

**Responsibilities:** Retain data for scenario continuity and audit visibility; support deterministic reset to baseline; avoid production retention claims.

**Inputs:** Demo scenario lifecycle and reset request.

**Outputs:** Current demo records or cleared/reset state.

**Dependencies:** Demo controls and audit requirements.

**Failure Handling:** Reset failure is visible and blocks a claimed clean baseline.

## 6. Audit Logs

**Purpose:** Preserve material decision and action traceability.

**Responsibilities:** Record assessment, cloud routing, retrieval, reasoning, plan, tool, communication, review, queue, synchronization, and role-visible outcome transitions.

**Inputs:** Domain events and actor role where applicable.

**Outputs:** Chronological audit entry.

**Dependencies:** All feature modules.

**Failure Handling:** A required human-review or high-impact transition cannot be represented as complete without its audit record.

## 7. Offline Queue

**Purpose:** Preserve locally created work through disconnection.

**Responsibilities:** Retain source identity, timestamp, validation state, queue state, retry/sync state, chronological order, and deduplication identity.

**Inputs:** Local event, acknowledgement, or deferred action.

**Outputs:** Synchronization-ready queue item and visible queue count.

**Dependencies:** Edge cache, Cloud Decision Manager, synchronization service.

**Failure Handling:** Invalid or conflicting items stay visibly unresolved; duplicate visible timeline entries are prevented.
