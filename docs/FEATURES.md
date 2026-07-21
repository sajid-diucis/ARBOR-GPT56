# Features

## 1. Edge Intelligence

### F-EDGE-01 — Local Observation Assessment

**Purpose:** Categorize simulated observations promptly.

**Description:** Evaluates observations locally as normal, attention, or emergency and preserves events during disconnection.

**Inputs:** Simulated observations, symptom input, connectivity state.

**Outputs:** Severity, local event, local synchronization state.

**User Value:** Provides immediate understandable status and offline continuity.

**Acceptance Criteria:** Abnormal simulated observations create visible severity; offline events remain viewable; no queued event is lost after reconnecting.

**Dependencies:** Monitoring input and consent context.

**Priority:** Must Have

## 2. Cloud Intelligence

### F-CLOUD-01 — Cloud Decision Manager

**Purpose:** Determine whether cloud reasoning should execute safely.

**Description:** Evaluates connectivity, API health, payload validation, timeout, retry eligibility, cloud route, and offline fallback.

**Inputs:** Network state, API health, payload status, retry state, event severity.

**Outputs:** Routing decision, execution state, retry state, fallback state.

**User Value:** Makes cloud dependency and safe fallback transparent.

**Acceptance Criteria:** Internet status, API health, payload validation, retry attempts, routing decision, and offline fallback are visible.

**Dependencies:** Edge Intelligence, Network Intelligence, Privacy Pipeline.

**Priority:** Must Have

## 3. Memory Retrieval

### F-MEM-01 — Similar Historical Context

**Purpose:** Retrieve comparable simulated historical cases before reasoning.

**Description:** Supplies relevant case count, comparison, and context summary to reasoning.

**Inputs:** Sanitized current observations and symptom context.

**Outputs:** Retrieved-case count, similarity comparison, retrieval status.

**User Value:** Makes contextual reasoning visible.

**Acceptance Criteria:** Retrieved count and comparison are displayed; historical context influences reasoning; failures are handled gracefully.

**Dependencies:** Cloud Decision Manager.

**Priority:** Must Have

## 4. Explainability Engine

### F-EXP-01 — Decision Explanation

**Purpose:** Explain every important AI decision.

**Description:** Presents evidence, reason, historical comparison, confidence, and recommended action.

**Inputs:** Assessment, retrieval context, routing decision, plan state.

**Outputs:** Explainable decision record.

**User Value:** Supports trust, review, and judging.

**Acceptance Criteria:** Every important decision exposes evidence, reason, historical comparison, confidence, and recommended action; no diagnosis is presented.

**Dependencies:** Memory Retrieval and local assessment.

**Priority:** Must Have

## 5. Planning

### F-PLAN-01 — Adaptive Care Plan

**Purpose:** Turn assessment into practical next steps.

**Description:** Selects ordered actions based on urgency, availability, network conditions, and execution outcomes.

**Inputs:** Reasoning output, severity, availability, tool results.

**Outputs:** Goal, tasks, current task, next task, alternative strategy, owner.

**User Value:** Makes responsibility and next action clear.

**Acceptance Criteria:** Dashboard displays goal, ordered tasks, current task, completed tasks, next task, alternative strategy, and plan owner.

**Dependencies:** Explainability Engine and Adaptive Tool Calling.

**Priority:** Must Have

## 6. Adaptive Tool Calling

### F-ADAPT-01 — Execution and Recovery

**Purpose:** Execute planned actions transparently and adapt to results.

**Description:** Records tool execution, result, planner decision, next tool, retries, alternatives, completion, and human review.

**Inputs:** Current plan task, execution outcome, retry state, review state.

**Outputs:** Execution timeline and updated plan state.

**User Value:** Shows resilient coordination rather than opaque automation.

**Acceptance Criteria:** Timeline clearly shows `Tool → Result → Planner → Next Tool → Completion`, including retry, alternative selection, success/failure, and human review checkpoint.

**Dependencies:** Planning and Communication.

**Priority:** Must Have

## 7. Communication

### F-COM-01 — Role-Aware Notification

**Purpose:** Inform the appropriate people according to plan and urgency.

**Description:** Tracks simulated communications to patient, caregiver, doctor, emergency contact, and responder.

**Inputs:** Plan task, recipient role, approved context.

**Outputs:** Notification, delivery, and acknowledgement state.

**User Value:** Makes escalation responsibility visible.

**Acceptance Criteria:** Relevant recipients and delivery state are visible; acknowledgements appear in the timeline.

**Dependencies:** Planning and Privacy Pipeline.

**Priority:** Must Have

## 8. Network Intelligence

### F-NET-01 — Network Quality Visibility

**Purpose:** Monitor network quality and adapt cloud communication.

**Description:** Displays connectivity, latency, packet loss, bandwidth, compression mode, and offline mode.

**Inputs:** Connectivity measurements.

**Outputs:** Network-quality summary and routing context.

**User Value:** Explains cloud, degraded, and offline behavior.

**Acceptance Criteria:** Dashboard displays connectivity, latency, packet loss, bandwidth, compression mode, and offline mode.

**Dependencies:** Cloud Decision Manager.

**Priority:** Should Have

## 9. Privacy Pipeline

### F-PRIV-01 — Cloud-Safe Payload Transformation

**Purpose:** Protect sensitive patient information before cloud transmission.

**Description:** Visualizes raw data transformation through feature extraction, anonymization, encryption, and cloud payload preparation.

**Inputs:** Raw simulated event data.

**Outputs:** Minimum-necessary cloud-safe payload representation.

**User Value:** Makes privacy protection demonstrable.

**Acceptance Criteria:** Dashboard visualizes `Raw Data → Feature Extraction → Anonymization → Encryption → Cloud Payload`; unnecessary personally identifiable information is not transmitted.

**Dependencies:** Edge Intelligence and Cloud Decision Manager.

**Priority:** Must Have

## 10. Confidence Evolution

### F-CONF-01 — Confidence Progression

**Purpose:** Show confidence changes across reasoning stages.

**Description:** Displays confidence from initial assessment through retrieval, reasoning, planning, and final decision.

**Inputs:** Stage-level decision outputs.

**Outputs:** Confidence progression.

**User Value:** Clarifies that confidence is contextual and evolving.

**Acceptance Criteria:** Dashboard displays `Initial → Memory Retrieval → Reasoning → Planning → Final Decision` confidence progression.

**Dependencies:** Memory Retrieval, Explainability, Planning.

**Priority:** Should Have

## 11. Role-Based Data Visibility

### F-VIS-01 — Minimum-Necessary Role Views

**Purpose:** Ensure every user role only sees the minimum information required for its responsibilities.

**Description:** Applies role-aware visibility together with the Privacy Pipeline. The Privacy Pipeline protects data before cloud transmission; Role-Based Data Visibility controls which approved information is displayed after it is available to the product.

**Inputs:** Viewer role, approved event context, plan state, communication state, privacy-pipeline status.

**Outputs:** Role-appropriate dashboard content and restricted-content state.

**Role Visibility:**

| Role | May View | Must Not View |
|---|---|---|
| Patient | Own current status, symptom input, recommended next action, plan progress, notification and synchronization state. | Other recipients' private notes, unrelated historical cases, or unnecessary identifiers. |
| Caregiver | Patient urgency, suggested action, plan owner, escalation progress, and acknowledgement state. | Raw sensor details not needed for support, unrelated historical cases, or private clinician notes. |
| Doctor | Relevant observations, symptom context, evidence, historical comparison, confidence, plan, and communication status. | Unrelated patient history or unnecessary recipient-private information. |
| Emergency Responder | Emergency severity, timestamp, key observations, patient contact context, and current escalation state. | Unrelated history, broad historical-case detail, and non-essential care-circle information. |
| Hackathon Judge | Simulated, de-identified demonstration state for routing, reasoning, planning, execution, privacy, network, and offline behavior. | Raw personally identifiable information or hidden sensitive content. |

**User Value:** Protects patient privacy while ensuring every participant has the context needed to act.

**Acceptance Criteria:** Each role sees only the listed permitted context; Emergency Responder view excludes unrelated history; Hackathon Judge view is de-identified; restricted information is never exposed through dashboard panels, event timelines, or notifications; visibility rules operate together with Privacy Pipeline status.

**Dependencies:** F-PRIV-01, F-DASH-01, F-COM-01.

**Priority:** Must Have

## 12. Dashboard and Offline Mode

### F-DASH-01 — Shared Care Timeline

**Purpose:** Show status, decisions, plan progress, and synchronization state.

**Description:** Presents role-appropriate live and historical care context.

**Inputs:** Events, decisions, plans, communications, queue state.

**Outputs:** Current status and chronological timeline.

**User Value:** Lets each viewer understand what happened and what is next.

**Acceptance Criteria:** Severity, rationale, next action, owner, and sync state are understandable on one screen.

**Dependencies:** All core features.

**Priority:** Must Have
