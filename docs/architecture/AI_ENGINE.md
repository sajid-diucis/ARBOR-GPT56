# AI Engine Architecture

## 1. Purpose

Define the decision-support pipeline that produces explainable, non-diagnostic recommendations and adaptive plans. This document describes responsibility boundaries, not clinical diagnosis or new AI capabilities.

## 2. Pipeline Overview

```mermaid
flowchart LR
  E[Safe Edge Event] --> C[Cloud Decision Manager]
  C -->|Approved| M[Memory Retrieval]
  M --> X[Context Comparison]
  X --> R[Reasoning]
  R --> K[Risk Assessment]
  K --> P[Planning Engine]
  P --> T[Adaptive Tool Calling]
  T --> G[Communication Generation]
  R --> Q[Explainability and Confidence]
  P --> H[Human Review when required]
  C -->|Offline| F[Local Fallback and Deferred Work]
```

## 3. Cloud Decision Manager

**Purpose:** Decide whether cloud-assisted reasoning can execute safely.

**Responsibilities:** Check connectivity, latency, packet loss, bandwidth, API health, payload validity, timeout state, retry eligibility, cloud route, reduced route, and offline fallback.

**Inputs:** Privacy-safe payload, network intelligence, API health, retry count.

**Outputs:** Route decision and visible execution state.

**Dependencies:** Edge processing, Privacy Pipeline, Network Intelligence.

**Failure Handling:** Cloud route is denied on invalid payload or unavailable conditions; one eligible retry may occur; otherwise use offline fallback and queue deferred work.

## 4. Memory Retrieval

**Purpose:** Retrieve comparable simulated history before cloud reasoning.

**Responsibilities:** Identify relevant cases, count results, compare similarity, and provide contextual summary.

**Inputs:** Sanitized event features and symptom context.

**Outputs:** Retrieval status, count, comparison, contextual summary.

**Dependencies:** Approved cloud route and simulated historical context.

**Failure Handling:** Return no-match, unavailable, or failed status visibly; do not block local/reduced-context reasoning.

## 5. Context Comparison

**Purpose:** Distinguish current event evidence from comparable historical patterns.

**Responsibilities:** Present relevant similarities and differences for explainability.

**Inputs:** Current event and retrieved cases.

**Outputs:** Historical comparison.

**Dependencies:** Memory Retrieval.

**Failure Handling:** State that historical comparison is unavailable or absent rather than inferring it.

## 6. Reasoning and Risk Assessment

**Purpose:** Convert current and historical context into non-diagnostic urgency and recommended action.

**Responsibilities:** Combine local severity, symptom context, safe cloud context, and comparison; classify normal, attention, or emergency; identify evidence and recommendation.

**Inputs:** Local assessment, sanitized event, retrieval comparison, routing state.

**Outputs:** Risk category, evidence, reason, recommended action.

**Dependencies:** Edge Intelligence, Cloud Decision Manager, Memory Retrieval.

**Failure Handling:** Use local assessment and clearly reduced-context explanation when cloud or retrieval is unavailable. Never state a diagnosis.

## 7. Planning Engine

**Purpose:** Generate adaptive action plans before execution.

**Responsibilities:** Define goal, order tasks, assign owner, identify current/completed/next tasks, define alternative strategy, produce an Execution Plan, consume Execution Results, and decide whether to continue, modify the plan, request review, defer, or stop.

**Inputs:** Risk assessment, availability, network state, prior execution results.

**Outputs:** Planning session, ordered task state, and an Execution Plan for one approved next step.

**Dependencies:** Reasoning output, availability, network state, and returned Execution Results.

**Failure Handling:** Create safe local/deferred plan or alternative strategy if a contact, route, or returned Execution Result prevents continuation. Planning does not invoke or depend on Tool Execution directly.

## 8. Adaptive Tool Calling

**Purpose:** Execute one approved Execution Plan step transparently.

**Responsibilities:** Execute the tool named by the Execution Plan, record execution and result, apply only the plan-authorized bounded retry, and return an Execution Result to Planning Engine. It does not choose a next task, modify a plan, or select an alternative strategy.

**Inputs:** Execution Plan, tool outcome, retry eligibility, review state.

**Outputs:** Execution timeline and Execution Result.

**Dependencies:** Execution Plan, approved tool registry, and Communication Generation when the plan step is a communication action.

**Failure Handling:** Timeline follows `Tool → Result → Planning Engine → Next Execution Plan → Completion`; bounded retry occurs only when explicitly authorized by the Execution Plan; all success, failure, timeout, or deferred results return to Planning Engine for the next decision.

## 8.1 Execution Feedback Boundary

**Purpose:** Keep planning ownership separate from tool execution ownership.

**Responsibilities:** Planning Engine produces an Execution Plan; Adaptive Tool Calling executes exactly one step; Adaptive Tool Calling returns an Execution Result; Planning Engine alone decides whether to continue, modify the plan, select an alternative, request human review, defer, or stop.

**Inputs:** Execution Plan and Execution Result.

**Outputs:** Next Execution Plan or terminal plan state.

**Dependencies:** Planning Engine and Adaptive Tool Calling communicate only through these two contracts.

**Failure Handling:** A failed or timed-out step is represented as an Execution Result and cannot directly mutate the plan.

## 9. Communication Generation

**Purpose:** Create role-appropriate simulated notification state.

**Responsibilities:** Generate approved content for patient, caregiver, doctor, emergency contact, and responder; track delivery and acknowledgement.

**Inputs:** Planned communication task, recipient role, role-filtered context.

**Outputs:** Communication record and outcome.

**Dependencies:** Planning, Role-Based Data Visibility, Privacy Pipeline.

**Failure Handling:** Delivery failure is returned to planner; unsafe visibility context blocks sending.

## 10. Explainability and Confidence Evolution

**Purpose:** Make important AI decisions inspectable.

**Responsibilities:** Expose evidence, reason, historical comparison, confidence, recommended action, and confidence progression from Initial through Final Decision.

**Inputs:** Local assessment, retrieval result, reasoning output, plan feasibility.

**Outputs:** Explanation record and stage-level confidence values.

**Dependencies:** Reasoning, Planning, Memory Retrieval.

**Failure Handling:** Confidence reflects reduced context or failed retrieval; explanation explicitly identifies unavailable context.

## 11. Human Review

**Purpose:** Require human approve/reject control for high-impact actions.

**Responsibilities:** Display recommendation and support; request review; record decision/rationale; update plan and communication; write timeline and audit event.

**Inputs:** High-impact plan state and recommendation.

**Outputs:** Approved, rejected, or pending review outcome.

**Dependencies:** Planning Engine, Communication Generation, Audit Log.

**Failure Handling:** The action remains pending when review is unavailable; no automatic bypass is permitted.

## 12. Retry and Offline Fallback Rules

**Purpose:** Keep the workflow resilient without hidden behavior.

**Responsibilities:** Allow one bounded eligible retry, log each attempt, choose alternative strategy, queue deferred work offline, and show state on dashboard.

**Inputs:** Timeout/failure result, network route, plan alternative.

**Outputs:** Retry, alternative, deferred, or completed state.

**Dependencies:** Cloud Decision Manager, Planning Engine, Offline Queue.

**Failure Handling:** Never loop indefinitely, silently discard work, or hide degraded context.
