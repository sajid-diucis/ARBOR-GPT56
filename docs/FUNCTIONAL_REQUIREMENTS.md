# Functional Requirements

| ID | Description | Priority | Acceptance Criteria | Related Feature |
|---|---|---|---|---|
| FR-01 | Display current simulated monitoring state. | Must Have | State is normal, attention, or emergency and has a timestamp. | F-EDGE-01 |
| FR-02 | Create an event for configured concerning observations. | Must Have | Event contains observations, severity, and timestamp. | F-EDGE-01 |
| FR-03 | Capture patient symptom input. | Must Have | Input is recorded in the relevant event history. | F-EDGE-01 |
| FR-04 | Determine safe cloud-routing state. | Must Have | Internet, API health, payload validation, routing, retry, and fallback states are visible. | F-CLOUD-01 |
| FR-05 | Retrieve comparable simulated historical cases. | Must Have | Retrieved count, similarity comparison, and retrieval status are visible. | F-MEM-01 |
| FR-06 | Explain important decisions. | Must Have | Evidence, reason, historical comparison, confidence, and recommended action are visible without diagnosis. | F-EXP-01 |
| FR-07 | Create adaptive care plans. | Must Have | Goal, ordered tasks, current task, completed tasks, next task, alternative strategy, and owner are visible. | F-PLAN-01 |
| FR-08 | Execute planned actions with visible adaptation. | Must Have | Tool, result, planner, next tool, completion, retry, alternative, and review state are visible. | F-ADAPT-01 |
| FR-09 | Create role-aware simulated notifications. | Must Have | Recipient role and delivery state are visible. | F-COM-01 |
| FR-10 | Record acknowledgements. | Should Have | Acknowledgement role and timestamp appear in timeline. | F-COM-01 |
| FR-11 | Display network intelligence. | Should Have | Connectivity, latency, packet loss, bandwidth, compression, and offline state are visible. | F-NET-01 |
| FR-12 | Apply privacy transformation before cloud transmission. | Must Have | Pipeline stages are displayed and cloud payload excludes unnecessary identifiers. | F-PRIV-01 |
| FR-13 | Display confidence evolution. | Should Have | Confidence is visible across all five defined stages. | F-CONF-01 |
| FR-14 | Show chronological event and decision history. | Must Have | Timeline includes assessment, routing, reasoning, plan, communication, and synchronization changes. | F-DASH-01 |
| FR-15 | Queue activity while offline. | Must Have | Offline indicator and queue count are visible. | F-DASH-01 |
| FR-16 | Synchronize queued activity after reconnect. | Must Have | Queue clears after successful synchronization and events are not duplicated. | F-DASH-01 |
| FR-17 | Support human review before high-impact action. | Must Have | Review checkpoint and outcome are visible in plan and execution history. | F-ADAPT-01 |
| FR-18 | Apply role-based minimum-necessary visibility to every dashboard view, timeline entry, and notification. | Must Have | Patient, caregiver, doctor, emergency responder, and hackathon judge views expose only their documented permitted context; restricted information is not displayed. | F-VIS-01 |
| FR-19 | Restrict emergency responder and hackathon judge views to privacy-appropriate context. | Must Have | Emergency responder view excludes unrelated history and non-essential care-circle information; hackathon judge view is simulated and de-identified. | F-VIS-01, F-PRIV-01 |
| FR-20 | Explicitly support a human-review decision workflow for high-impact actions. | Must Have | Human Review panel becomes visible; reviewer can approve or reject; decision is recorded in the event timeline and audit log; related communication state updates accordingly. | F-ADAPT-01 |
