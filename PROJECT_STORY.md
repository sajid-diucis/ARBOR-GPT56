# ARBOR: Making an Emergency Workflow Visible

## What Inspired Us

ARBOR began with a simple problem: an alert alone is not enough when a maternal condition may be worsening at home.

A patient needs to know whether she is safe. A caregiver needs a clear decision to make. A doctor needs a concise clinical view, not a developer console. And a hackathon judge needs to see whether an AI system is genuinely coordinating action or merely displaying a convincing chat response.

The project was inspired by the gap between *detecting* a concerning signal and *coordinating* a useful response. In a home-care situation, a preferred doctor might be unavailable, a caregiver may have practical constraints, the connection may drop at the worst possible time, and no one should have to infer the system's reasoning from a vague alert.

ARBOR is therefore a demo of an AI-supported maternal emergency coordination workflow. It uses simulated patients, sensor events, clinicians, ambulances, and care partners. It does not diagnose, replace medical professionals, or connect to real hospitals. The aim is to make the coordination process understandable, explainable, and resilient.

## The Product Idea

The central design question was:

> Can an AI agent show not only a risk assessment, but also what it will do next, why it chose that action, what changed when a person objected, and what happened during a connectivity loss?

The resulting story is:

```text
Live simulated sensor data
        ↓
Clinical assessment with evidence and confidence
        ↓
One evolving emergency session and care plan
        ↓
Local doctor / ambulance / report tools
        ↓
Caregiver and doctor decisions
        ↓
Visible replanning and recovery
```

At a conceptual level, the demo expresses risk as a function of supplied evidence rather than a diagnosis:

\[
\text{coordination urgency} = f(\text{current sensors},\; \text{demo patient context},\; \text{clinical guidance},\; \text{network state})
\]

The important point is not the mathematical form of \(f\). It is that ARBOR exposes the inputs, the evidence, the confidence, the plan, and the consequences of changed constraints.

## How We Built It

We deliberately built ARBOR as connected vertical slices instead of disconnected technical layers.

### 1. Live monitoring first

The first working slice streamed simulated heart rate, temperature, motion, and EMG data through FastAPI, PostgreSQL, WebSockets, and a live React dashboard. This created a visible foundation before any agent behavior was introduced.

### 2. Structured clinical assessment

We added a backend-only OpenAI-compatible provider client and required structured assessment output: risk level, confidence, concise summary, reasoning steps, evidence, recommendation, and ordered actions. The UI exposes the assessment and its input context instead of hiding AI behavior behind a conversational interface.

### 3. A plan that can execute tools

The assessment can produce actions such as finding a doctor, generating a report, notifying the caregiver, and finding an ambulance. These actions run against local demo registries. That distinction matters: the tools cause actual state changes inside the demo, while the outside world remains safely simulated.

### 4. Human input as agent input

The Caregiver workspace is not intended to be a general chatbot. A message is interpreted against the currently running emergency session. It can answer a question from current state, add constraints such as budget or doctor gender, trigger replanning, or request an existing tool.

For example, the intended demo begins with Dr Probha — available now, female, BDT 1500. If the caregiver asks for a female doctor under BDT 1000, the system updates the execution context, reruns the doctor tool, and selects Dr Akter — available now, female, BDT 750.

### 5. One platform, multiple workspaces

Rather than creating unrelated dashboards, we shaped ARBOR around one shared emergency state:

- **Mother:** sensors, safety status, and offline protection.
- **Caregiver:** current request, conversation, decision, and revised doctor offer.
- **Doctor:** patient context, clinical assessment, report, and decision controls.
- **Ambulance:** assignment, ETA, and status.
- **Judge:** assessment reasoning, evidence, plan, tool timeline, replanning, network state, and recovery trace.

### 6. Offline continuity as an explicit story

We separated **Offline**, **Recovery**, and normal **Online** operation. During offline protection, cloud-dependent work pauses while local monitoring, alarms, voice guidance, and ordered evidence capture continue. Recovery then analyzes the offline timeline, produces a continuity report, updates the doctor view, and only then returns to normal online operation.

## Challenges We Faced

The most valuable work came from finding problems that made a demo look convincing in code but unreliable to a first-time viewer.

### Realtime runtime failure

The backend initially produced the runtime error: *"No supported WebSocket library detected."* This prevented the core story from appearing live. We diagnosed it as a server runtime dependency problem and restored the WebSocket runtime rather than replacing the transport or changing frontend contracts.

### Local PostgreSQL setup on Windows

The app needed PostgreSQL, but the local environment was not initially ready. We had to separate application correctness from machine setup: install/configure PostgreSQL, create the demo database, keep credentials out of source control, and verify the backend could connect before treating the pipeline as working.

### A convincing assessment needs convincing live evidence

An Emergency assessment looked weak when the live sensor values still appeared mostly normal. We changed the simulator so each demo scenario produces appropriate, progressive values. In the emergency story, temperature, movement, EMG, and related observations visibly worsen over time. The judge can now see why the system considers the situation urgent.

### A network toggle is not an offline workflow

At first, selecting Offline only changed part of the presentation. The Offline Manager, planner, dashboards, and recovery display did not all react to one shared state. This made recovery look like a simple return from Offline to Online rather than a continuity-of-care process.

We corrected the concept: a single demo network controller drives the visible **Good**, **Weak**, **Offline**, **Recovering**, and **Online** states. The key lesson was that a status badge does not prove resilience; the timeline, preserved observations, paused plan, synchronized report, and resumed session must be visible.

### Two caregiver paths created contradictory behavior

There was an older approval path that could extract constraints and update the UI without routing through the planner and Tool Executor. As a result, the interface could appear to understand a request while the doctor search never actually changed.

We unified caregiver interaction around one path:

```text
Message → structured understanding → execution context → planner update
        → tool execution → result → stakeholder reply
```

This was essential for credible adaptation. A budget, location, gender, availability, or ambulance request must influence the actual local tool result, not just the text displayed in chat.

### Parallel plans caused stale tool results

The most subtle issue was that new sensor events could create competing emergency plans. A caregiver could request a doctor under a budget, then an older plan could later finish and overwrite the screen with a more expensive doctor.

We introduced an authoritative active emergency session with planner and execution versions. Sensor updates now add evidence to the same session. Reassessment can produce a later plan version, but stale execution is rejected. The principle became:

\[
\text{only the latest valid planner version may change the visible outcome}
\]

### Dashboard state must survive navigation without becoming stale

Persistent state is necessary when a judge switches among role workspaces. But persistence can become a bug when the backend has no active session and the UI still displays a previous doctor offer.

We found both sides of this issue: stale frontend presentation state and a backend branch that could return a completed previous plan to a new emergency request. The final behavior is intentionally specific: an active session persists across routes; a completed/missing session does not masquerade as a new emergency; and a fresh Emergency begins with the intended current offer.

### React update loop

While hydrating the current session on dashboard mount, an unconditional store update caused React's *Maximum update depth exceeded* error. The fix was not a new state framework. We guarded hydration with a stable session snapshot and only apply it when the server session meaningfully changes.

### Provider and secret handling

The project moved between OpenAI-compatible providers during development. We learned to keep the provider client backend-only, use environment variables, avoid returning keys or authorization headers to the UI, and ensure public-release files contain placeholders only. This was especially important because a polished demo can still fail the most basic release check if credentials are exposed.

## What We Learned

### Agentic behavior must be observable

An agent is not proven by calling an LLM. It is proven when a judge can follow:

```text
Human input
  → AI understanding
  → updated constraint
  → new plan version
  → tool call
  → tool result
  → visible stakeholder outcome
```

If one link is hidden, delayed, or silently fails, the system feels scripted.

### Reliability is part of product design

For a live demo, the first assessment, WebSocket connection, database connection, and cross-dashboard synchronization matter as much as the model prompt. We learned to treat graceful fallback, retries, clear degraded states, and startup validation as visible product behavior rather than infrastructure details.

### Role-based UX is not simply hiding panels

The Mother, Caregiver, Doctor, and Judge each need a different answer within seconds. The mother needs safety status; the caregiver needs a decision; the doctor needs clinical context; the judge needs to understand the agent. Reducing information was often more valuable than adding another technical visualization.

### Offline care needs a separate explanation

Offline continuity is not merely a reconnection indicator. The useful story is: patient protection remained active, observations were recorded, the cloud returned, evidence was organized, and the doctor received a durable continuity report. That is why ARBOR treats recovery as a clinical review workflow, not just normal online execution resumed.

## What ARBOR Demonstrates

ARBOR is a hackathon prototype, not a medical product. Its strongest claim is modest and testable:

> Given simulated maternal emergency evidence, ARBOR can make its assessment, plan, tool execution, human constraints, network adaptation, and offline recovery visible as one connected workflow.

It shows how a decision-support agent could coordinate information and people while staying transparent about what is simulated, what is uncertain, and where human review remains essential.

## What We Would Build Next

Before any real-world use, this project would need clinical validation, formal safety review, appropriate consent and governance, production authentication, real integration agreements, and robust data protection controls. Those are intentionally outside the hackathon scope.

For this submission, the focus remains clear: a reliable, understandable, live demonstration of adaptive AI-supported maternal emergency coordination.
