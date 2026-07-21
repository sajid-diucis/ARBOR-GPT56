# Frontend Architecture

## 1. Purpose

Define the presentation architecture for CareBridge without placing product decision-making in the client.

## 2. Folder Ownership

| Area | Purpose | Responsibilities | Inputs | Outputs | Dependencies | Failure Handling |
|---|---|---|---|---|---|---|
| Pages | Route-level composition | Arrange layouts and feature modules | Route state | Page view | Router, layouts | Route-level unavailable state. |
| Layouts | Shared screen structure | Navigation, role context, shell regions | Page content, role | Consistent frame | Reusable UI | Accessible compact layout. |
| Features | Product-panel UI ownership | Render panel data and local interactions | Typed view models | UI events | API/event clients | Loading/empty/error/offline states. |
| Components | Reusable presentation | Buttons, cards, tables, status displays | Props | Rendered controls | Design tokens | Safe visual fallback. |
| State | Presentation-only state | Role selection, filters, panel state | User action, snapshots | Display state | Features | Does not make business decisions. |
| API and stream clients | Transport integration | Fetch snapshots and receive events | Contracts | Typed updates | API Contract | Connection/error indicators. |

## 3. Pages and Layouts

**Purpose:** Compose a single care dashboard and limited supporting views without inventing additional workflows.

**Responsibilities:** Provide route-level shell, selected-role context, dashboard composition, review interaction placement, and demo-control placement.

**Inputs:** Route, selected viewer role, typed data snapshots.

**Outputs:** Accessible page layouts and submitted user actions.

**Dependencies:** Routing, feature folders, shared contracts.

**Failure Handling:** Routes render a user-readable unavailable state rather than a blank screen.

## 4. Feature Folders and Dashboard Ownership

| Feature Folder | Purpose | Displayed Data | Dependencies | Failure Handling |
|---|---|---|---|---|
| live-sensor-monitor | Current monitored state | Severity, timestamp, symptoms | Sensor-event read model | Stale or unavailable sensor state. |
| network-intelligence | Network visibility | Connectivity, latency, loss, bandwidth, compression, offline | Network state | Last known metrics with timestamp. |
| cloud-decision-manager | Cloud safety visibility | API health, validation, route, retry, fallback | Cloud decision read model | Offline/fallback explanation. |
| memory-retrieval | Context visibility | Count, similarity, retrieval state | Reasoning session | No-match or unavailable state. |
| reasoning-graph | Explainability | Evidence, reason, confidence, action | Reasoning session | Reduced-context explanation. |
| planning-timeline | Plan visibility | Goal, tasks, owner, alternatives | Planning session | Deferred/local plan state. |
| tool-execution-timeline | Action visibility | Tool, result, planner, next tool, completion | Tool execution | Timeout, retry, failed, review state. |
| privacy-payload-viewer | Privacy visibility | Transformation stages, safe payload status | `GET /v1/patients/{patientId}/privacy-payload-history` and `privacy.payloads` | Validation blocked or restricted state. |
| event-timeline-offline-queue | History and queue | Events, audit entries, queue and sync state | Timeline and local cache | Local-only/sync-error state. |
| communications | Recipient states | Delivery and acknowledgement | Communication records | Failed/deferred delivery state. |
| human-review | Review workflow | Recommendation, decision, timestamp, rationale | `GET /v1/patients/{patientId}/human-reviews?status=pending` and `human.reviews` | Pending, restricted, or unavailable reviewer state. |

## 5. Component Hierarchy

**Purpose:** Keep reusable visual primitives separate from feature-specific panels.

**Responsibilities:** Feature panels compose reusable status, timeline, data-display, empty-state, error-state, and accessibility primitives.

**Inputs:** Typed feature view models and presentation props.

**Outputs:** Consistent role-filtered UI.

**Dependencies:** Shared design primitives and feature contracts.

**Failure Handling:** All primitives support disabled, loading, error, and restricted states.

## 6. State Ownership

**Purpose:** Avoid duplicated business state.

**Responsibilities:** Frontend owns selected role, filters, local panel expansion, loading indicators, and transient form state only.

**Inputs:** User choices and backend snapshots/events.

**Outputs:** Derived presentation state and command submissions.

**Dependencies:** Typed API and WebSocket contracts.

**Failure Handling:** Client state never substitutes a failed backend decision; it displays the authoritative failure or fallback state.

## 7. Routing

**Purpose:** Provide predictable navigation for dashboard and required interactions.

**Responsibilities:** Resolve dashboard, role-aware views, review interaction context, and demonstration controls without duplicating product logic.

**Inputs:** URL state and selected role.

**Outputs:** Composed page.

**Dependencies:** Page modules and role-visibility contract.

**Failure Handling:** Unknown or unauthorized role context leads to restricted-content view.

## 8. API and WebSocket Integration

**Purpose:** Consume backend state and commands consistently.

**Responsibilities:** Request snapshots, submit user acknowledgements/review actions, subscribe to streaming state updates, reconcile local cache when reconnecting.

**Inputs:** Versioned REST responses and typed stream events.

**Outputs:** Feature view-model updates.

**Dependencies:** API_CONTRACT.md, shared DTOs.

**Failure Handling:** Transport errors display retry availability, last-update time, and offline/local-only state. The client never retries business actions outside backend-defined rules.

## 9. Role-Based Dashboard Behavior

**Purpose:** Enforce minimum-necessary display after backend visibility filtering.

**Responsibilities:** Render only approved fields; present restricted-content state; avoid deriving sensitive information through aggregation or hidden fields.

**Inputs:** Role-filtered read models and selected role.

**Outputs:** Patient, caregiver, doctor, responder, or judge view.

**Dependencies:** Role-Based Data Visibility and Privacy Pipeline outputs.

**Failure Handling:** Missing visibility policy or role context defaults to restricted display, not broader display.

## 9.1 Privacy Payload and Human Review Transport Ownership

**Purpose:** Define authoritative transport sources for the Privacy & Payload Viewer and Human Review panel.

**Responsibilities:** Privacy Pipeline owns safe payload-history read models and publishes `privacy.payloads` updates; Human Review owns pending/current review read models and publishes `human.reviews` lifecycle updates. Frontend feature folders render these role-filtered responses and do not derive protected or review state locally.

**Inputs:** Privacy-payload history response, pending-review response, `privacy.payloads`, and `human.reviews` events.

**Outputs:** Current panel presentation state, including restricted, loading, empty, error, offline, and live states.

**Dependencies:** API_CONTRACT.md, Privacy Pipeline, Human Review, Role-Based Data Visibility, WebSocket client.

**Failure Handling:** Each panel loads its REST snapshot on entry and reconnect; while connected it applies its named WebSocket event stream. If streaming is unavailable, the panel performs bounded periodic snapshot refresh; if offline, it shows last known safe state and does not infer new payload or review outcomes.

## 10. Loading, Error, Responsive, and Accessibility Behavior

**Purpose:** Keep the dashboard usable in demo and degraded conditions.

**Responsibilities:** Every panel provides loading, empty, error, offline, and live states; layouts remain usable on desktop and narrow screens; severity uses text in addition to color; keyboard interaction and readable contrast are preserved.

**Inputs:** Data lifecycle and viewport state.

**Outputs:** Accessible responsive presentation.

**Dependencies:** Feature panels and reusable UI.

**Failure Handling:** Error and stale states retain clear timestamp and safe next action instead of masking uncertainty.
