# Backend Architecture

## 1. Purpose

Define modular backend ownership for CareBridge decision support, coordination, synchronization, and auditability.

## 2. Application Layers

| Layer | Purpose | Responsibilities | Inputs | Outputs | Dependencies | Failure Handling |
|---|---|---|---|---|---|---|
| Controllers | Transport boundary | Validate request shape and invoke service | Request DTO | Typed response/error | Contracts, services | Map validation and domain errors. |
| Services | Business orchestration | Coordinate feature workflows and state transitions | Valid commands/events | Domain outcomes | Repositories, feature services | Return typed failure/fallback outcome. |
| Repositories | Durable access | Read/write owned entities | Entity operations | Persisted records | Persistence | No planning/reasoning logic. |
| Background workers | Deferred processing | Queue sync, retries, event publication | Deferred tasks | Completion events | Services, repositories | Mark deferred/failed safely. |
| Real-time gateway | Streaming boundary | Publish authorized changes | Domain events | Stream events | Contracts, visibility rules | Connection state only; no durable ownership. |

## 3. Controllers

**Purpose:** Provide versioned transport entry points.

**Responsibilities:** Receive requests, authenticate demo context where applicable, validate schemas, pass commands to services, return typed results.

**Inputs:** REST commands and WebSocket connection requests.

**Outputs:** DTO responses, typed error responses, stream subscriptions.

**Dependencies:** API contract, dependency injection, validation.

**Failure Handling:** Reject malformed or invalid-state requests; never contain planning, routing, or privacy decisions.

## 4. Services and Module Ownership

| Module | Purpose | Responsibilities | Inputs | Outputs | Dependencies | Failure Handling |
|---|---|---|---|---|---|---|
| Sensor Events | Manage simulated event lifecycle | Validate and persist event, request local/cloud flow | Sensor event | Event state | Edge sync, repository | Validation error state. |
| Cloud Decision | Safely route assisted work | Network/API/payload check, timeout/retry/fallback | Safe payload, metrics | Route decision | Network, privacy | Offline fallback. |
| Memory Retrieval | Supply similar context | Retrieve and summarize comparable simulated cases | Event features | Retrieval result | Stored simulated history | Graceful unavailable/no-match state. |
| Reasoning and Explainability | Produce decision support | Risk, evidence, confidence, action explanation | Event and retrieval context | Reasoning session | Cloud route | Reduced-context result. |
| Planning | Coordinate next steps | Goal, tasks, owners, alternatives, replanning, and Execution Plan production | Reasoning, availability, network state, Execution Results | Planning session and Execution Plan | Reasoning, availability, network state | Alternative/local/deferred plan. |
| Adaptive Tools | Execute one approved step | Tool lifecycle, plan-authorized retry, and Execution Result production | Execution Plan | Execution timeline and Execution Result | Execution Plan, approved tool registry | Bounded retry, then return result to Planning. |
| Communications | Track notifications | Role-aware delivery and acknowledgements | Approved plan task | Communication state | Visibility policy | Return failure to plan. |
| Human Review | Capture control point | Request, approve/reject, audit outcome | Review request | Review outcome | Planning, communication | Pending state until outcome. |
| Offline Queue | Reconcile deferred state | Validate, order, deduplicate, synchronize | Queue items | Sync outcome | Repositories | Preserve queue and failure state. |
| Audit Log | Preserve traceability | Record material transitions | Domain events | Immutable audit entries | All modules | Audit failure is visible and blocks completion where required. |

## 5. Repositories

**Purpose:** Isolate persistence from business logic.

**Responsibilities:** Store and retrieve entities defined in DATABASE.md, apply ownership boundaries, support timeline and idempotent queue reconciliation.

**Inputs:** Valid entity operations.

**Outputs:** Durable records and query results.

**Dependencies:** Persistence layer and transaction boundary.

**Failure Handling:** Return typed persistence errors; never implement planning, visibility, or reasoning decisions.

## 6. Background Workers

**Purpose:** Execute deferred, non-interactive coordination work.

**Responsibilities:** Perform plan-authorized bounded retry work, synchronize offline queue items after reconnect, emit state updates, and preserve execution timeline order.

**Inputs:** Deferred queue item or eligible retry task.

**Outputs:** Completion, failed, deferred, or fallback event.

**Dependencies:** Cloud Decision Manager, repositories, event publishing.

**Failure Handling:** One retry where authorized by the Execution Plan; otherwise return an Execution Result to Planning Engine and never silently discard work.

## 7. Dependency Injection, Validation, Logging, and Configuration

| Concern | Purpose | Responsibilities | Inputs | Outputs | Dependencies | Failure Handling |
|---|---|---|---|---|---|---|
| Dependency injection | Controlled service assembly | Provide module dependencies at runtime | Configuration | Service graph | Configuration | Startup fails clearly on missing dependency. |
| Validation | Boundary safety | Validate commands, queue items, state transitions | DTOs/events | Validated data or error | Shared schemas | Reject unsafe input. |
| Logging | Operational traceability | Record technical outcomes without sensitive data | Service events | Structured operational logs | Configuration | Log safe error metadata. |
| Configuration | Runtime behavior | Supply non-secret settings, routes, timeouts | Environment configuration | Valid runtime settings | Deployment | Fail startup for invalid required settings. |

## 8. Exception Handling and Health Checks

**Purpose:** Make runtime failures observable and safe.

**Responsibilities:** Convert errors to typed responses; expose health for application, persistence, stream readiness, and cloud decision dependency state.

**Inputs:** Exceptions and dependency status.

**Outputs:** Error model, health status, audit/operational event.

**Dependencies:** Controllers, services, configuration.

**Failure Handling:** Health reports degraded dependencies; domain workflows choose documented fallback rather than reporting healthy incorrectly.
