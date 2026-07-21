# User Stories

## 1. Patient

### US-PAT-01 — Current Status

As a patient, I want to see my current monitoring status in plain language, so that I know whether I should take action.

**Acceptance Criteria**

- Status is normal, attention, or emergency.
- Status includes last-updated time and next action.
- The interface does not present a diagnosis.

### US-PAT-02 — Symptom Input

As a patient, I want to confirm or add symptoms, so that my context is included in the assessment.

**Acceptance Criteria**

- The response is captured in the event history.
- The resulting assessment status is visible.

### US-PAT-03 — Offline Assurance

As a patient, I want to see queued activity while offline, so that I know my information was retained.

**Acceptance Criteria**

- Offline state and queue count are visible.
- Synchronization outcome is visible after reconnecting.

## 2. Caregiver

### US-CAR-01 — Contextual Alert

As a caregiver, I want to receive an understandable urgent alert, so that I can support the patient promptly.

**Acceptance Criteria**

- Alert includes severity, time, suggested action, and delivery state.
- Acknowledgement is recorded in the timeline.

### US-CAR-02 — Escalation Visibility

As a caregiver, I want to see plan progress, so that I understand who is responding and what happens next.

**Acceptance Criteria**

- Current plan owner and next task are visible.
- Alternative strategy is visible when the preferred path fails.

## 3. Doctor

### US-DOC-01 — Review Context

As a doctor, I want to review concise event context and explanation, so that I can make a timely decision.

**Acceptance Criteria**

- View includes evidence, reason, historical comparison, confidence, plan, and timestamps.
- Facts and recommendations are distinguishable.

### US-DOC-02 — Set Availability

As a doctor, I want to communicate availability, so that planning can choose an appropriate path.

**Acceptance Criteria**

- Availability changes affect the visible plan.
- Unavailability results in a recorded alternative strategy.

## 4. Emergency Responder

### US-RES-01 — Emergency Handoff

As an emergency responder, I want minimum necessary emergency context, so that I can act without searching irrelevant history.

**Acceptance Criteria**

- View includes urgency, timestamp, key observations, contact context, and escalation state.
- Unrelated history is excluded.

## 5. Hackathon Judge

### US-JDG-01 — Inspect Decisions

As a hackathon judge, I want to inspect AI and planning decisions, so that I can assess transparency.

**Acceptance Criteria**

- Important decisions show evidence, reason, historical comparison, confidence, and recommended action.
- Cloud routing, privacy, and fallback state are visible.

### US-JDG-02 — Test Resilience

As a hackathon judge, I want to trigger failure conditions, so that I can verify adaptive behavior.

**Acceptance Criteria**

- Unavailability, timeout, offline, and reconnect conditions are visibly handled.
- Tool timeline shows result, planner response, and completion state.
