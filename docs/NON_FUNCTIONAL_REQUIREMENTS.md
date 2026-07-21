# Non-Functional Requirements

| Area | Requirement | Acceptance Criteria |
|---|---|---|
| Performance | Demo state changes should be prompt. | A triggered event is reflected within 2 seconds in demo conditions. |
| Reliability | Defined failures produce predictable visible outcomes. | Unavailability, timeout, offline, and reconnect scenarios each complete with a visible result. |
| Availability | Demonstration is independent of live clinical systems. | All required scenarios use prepared simulated data and controls. |
| Offline Capability | Essential local monitoring continuity is preserved. | Local state, event capture, queue visibility, and reconnect synchronization work. |
| Privacy | Only necessary cloud context is transmitted. | Cloud payload representation excludes unnecessary personally identifiable information. |
| Role-Based Privacy | Displayed information is limited by viewer responsibility as well as cloud-payload protection. | Patient, caregiver, doctor, emergency responder, and hackathon judge views expose only documented minimum-necessary context; restricted content is absent from dashboards, timelines, and notifications. |
| Security | Sensitive data and configuration remain protected. | No secrets or raw sensitive information appear in dashboard views or logs. |
| Accessibility | Important state is understandable to varied users. | Severity uses text in addition to color; key states are readable and reachable. |
| Responsiveness | Core status remains usable on typical demo screen sizes. | Status, next action, and timeline are readable without horizontal primary-content scrolling. |
| Maintainability | Product states remain consistently named. | Shared labels for severity, routing, plan, execution, queue, and synchronization are used. |
| Demo Stability | Demo controls are repeatable. | Reset restores a known baseline without stale alerts or duplicate queued items. |
