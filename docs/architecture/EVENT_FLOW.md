# Event Flow Architecture

## 1. Purpose

Define observable lifecycle flows for all documented scenarios. Each flow preserves local assessment, privacy transformation, role visibility, event history, and fallback behavior.

## 2. Normal Monitoring

**Purpose:** Demonstrate calm routine processing.

**Responsibilities:** Validate event, assess locally, evaluate route, optionally retrieve comparable context, explain normal status, maintain routine plan state.

**Inputs:** Normal simulated observation and optional symptom input.

**Outputs:** Normal status, explanation, confidence progression, timeline entry.

**Dependencies:** Edge, Cloud Decision Manager, AI Engine, Dashboard.

**Failure Handling:** If cloud is unavailable, show local normal assessment and deferred/reduced-context state.

## 3. Emergency Detection

**Purpose:** Demonstrate urgent, explainable coordination.

**Responsibilities:** Create emergency event, route safely, retrieve history when available, reason, plan, execute approved communication, request review when required.

**Inputs:** Emergency observation and optional symptom context.

**Outputs:** Emergency severity, evidence, plan, execution/communication state, audit entries.

**Dependencies:** All core modules.

**Failure Handling:** Route failure uses local urgency and plan fallback; high-impact action remains pending review.

## 4. Doctor Unavailable

**Purpose:** Demonstrate adaptive replanning.

**Responsibilities:** Record unavailability result, return outcome to planner, choose documented alternative, update owner/tasks/communications.

**Inputs:** Urgent plan and unavailable doctor result.

**Outputs:** Replanned strategy and execution timeline.

**Dependencies:** Planning produces an Execution Plan; Adaptive Tool Calling returns an Execution Result; Planning selects the alternative; Communication executes only the newly approved plan step.

**Failure Handling:** No repeated selection of unavailable contact; alternative or human-review state is visible.

## 5. Planner Retry and API Timeout

**Purpose:** Demonstrate bounded resilience.

**Responsibilities:** Record timeout, perform one plan-authorized retry when eligible, return Execution Result to Planning Engine, then allow Planning Engine to select alternative or fallback.

**Inputs:** Eligible timeout/failure.

**Outputs:** Tool/result/Planning Engine/next Execution Plan/completion timeline.

**Dependencies:** Cloud Decision Manager, Planning Engine, Adaptive Tool Calling, and the Execution Plan/Execution Result feedback boundary.

**Failure Handling:** No infinite retry; failure becomes alternative, deferred, or human-review state.

## 6. Offline Queue

**Purpose:** Preserve safe continuity while disconnected.

**Responsibilities:** Maintain local assessment and privacy processing, enqueue deferred activity, show local plan and queue state.

**Inputs:** Disconnected state and local event/action.

**Outputs:** Offline queue item, local fallback state, local timeline entry.

**Dependencies:** Edge, Privacy Pipeline, Local Cache.

**Failure Handling:** Event remains retained locally; cloud-only state is shown as deferred, not completed.

## 7. Reconnect

**Purpose:** Reconcile deferred activity after network recovery.

**Responsibilities:** Validate queued items, synchronize chronologically, deduplicate, update persistent history, resume eligible deferred work through Cloud Decision Manager.

**Inputs:** Reconnect state and offline queue.

**Outputs:** Sync result, updated queue count, reconciled timeline.

**Dependencies:** Offline Queue, Cloud Decision Manager, Persistence.

**Failure Handling:** Conflicts remain visible; items are not silently dropped or duplicated.

## 8. Human Review

**Purpose:** Demonstrate explicit control of high-impact recommendation.

**Responsibilities:** Show AI recommendation, request review, accept approve/reject, update plan and communication, append event timeline and audit log.

**Inputs:** Review-required plan state and reviewer decision.

**Outputs:** Approved/rejected/pending status and updated coordination state.

**Dependencies:** AI Engine, Planning, Communication, Audit Log, role visibility.

**Failure Handling:** Pending review blocks completion; unavailable reviewer state remains visible.

## 9. Notification Flow

**Purpose:** Deliver role-aware simulated communication.

**Responsibilities:** Select plan-approved recipient, apply minimum-necessary content, create delivery state, capture acknowledgement, return outcome to planner.

**Inputs:** Communication task, recipient role, approved context.

**Outputs:** CommunicationLog, acknowledgement, timeline event.

**Dependencies:** Planning, Privacy Pipeline, Role-Based Data Visibility.

**Failure Handling:** Delivery failure invokes documented retry/alternative/defer handling and never exposes restricted context.
