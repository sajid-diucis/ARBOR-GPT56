# Demo Scenarios

CareBridge has six official demo scenarios. Each scenario is run from a resettable simulated baseline.

## 1. Scenario 1 — Normal Monitoring

**Trigger:** Start from reset with normal simulated observations.

**System Behavior:** Performs local assessment, evaluates cloud-routing suitability, retrieves comparable context when available, produces a normal-status explanation, and maintains routine monitoring plan state.

**Expected Dashboard Updates:** Normal status, network state, cloud decision state, retrieval summary, explanation, confidence progression, privacy pipeline, routine plan, and empty or completed execution state.

**Expected Outcome:** Viewers understand calm monitoring and the transparency of normal operation.

## 2. Scenario 2 — Emergency Detection

**Trigger:** Inject a configured emergency observation with optional concerning symptom input.

**System Behavior:** Creates emergency event, evaluates cloud route, retrieves history, explains risk, creates an urgent plan, executes planned communications, and exposes human-review checkpoint where required.

**Expected Dashboard Updates:** Emergency status; evidence; routing and API health; memory comparison; explanation; confidence progression; plan goal, owner, and tasks; tool timeline; privacy pipeline; network state; communication state.

**Expected Outcome:** Viewers understand why the event is urgent, what will happen, and who is responsible.

## 3. Scenario 3 — Doctor Unavailable

**Trigger:** Preferred doctor is unavailable during an urgent plan.

**System Behavior:** Records the unavailable result, replans using alternative strategy, selects the next appropriate communication path, and updates ownership.

**Expected Dashboard Updates:** Availability outcome, replanning reason, alternative strategy, revised owner and tasks, tool timeline, explanation, confidence, privacy, network, and communication updates.

**Expected Outcome:** The event progresses without stalling on the unavailable doctor.

## 4. Scenario 4 — Timeout, Retry, and Fallback

**Trigger:** Simulate timeout during an eligible cloud or communication action.

**System Behavior:** Records timeout, performs one bounded retry, then records recovery or executes planned fallback.

**Expected Dashboard Updates:** API health, timeout and retry state, routing decision, planner decision, alternative selection, completion state, human-review state where applicable, and full tool timeline.

**Expected Outcome:** Viewers see transparent resilience with no infinite retry.

## 5. Scenario 5 — Offline, Reconnect, and Queue Synchronization

**Trigger:** Enable offline mode, create an event or acknowledgement, then reconnect.

**System Behavior:** Uses local assessment and privacy processing, queues deferred activity, displays offline fallback, then validates, synchronizes, and deduplicates after reconnect.

**Expected Dashboard Updates:** Offline indicator; network metrics; cloud offline route; queue count; deferred retrieval or reasoning state; local plan; privacy pipeline; synchronization progress; reconciled timeline.

**Expected Outcome:** The product remains informative offline and catches up transparently after reconnection.

## 6. Scenario 6 — Human Review Decision

**Trigger:** A high-impact AI recommendation reaches its required human-review checkpoint.

**System Behavior:** Displays the AI recommendation and supporting context; requests human review; records an approve or reject decision; updates the plan and related communication state based on the decision; writes the action to the event timeline and audit history.

**Expected Dashboard Updates:** Human Review panel becomes visible; reviewer identity by role, decision, timestamp, and rationale are displayed; plan state reflects approval or rejection; communication status updates accordingly; event timeline and audit-history state include the decision.

**Expected Outcome:** Viewers can verify the complete `AI Recommendation → Human Review Requested → Approve / Reject → System Response → Timeline Updated` workflow.
