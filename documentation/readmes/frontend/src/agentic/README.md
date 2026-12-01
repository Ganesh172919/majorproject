# Agentic AI Frontend Submodule (`frontend/src/agentic/`)

## 1. Submodule Purpose & Architecture

This directory houses the user interface components specifically dedicated to **Approach 3: Agentic AI Orchestration**. It provides tools for submitting claims, observing the execution of autonomous agents, inspecting timeline audit trails, and interacting with the copilot.

```mermaid
flowchart TD
    Dashboard["pages/AgenticDashboard.tsx (Layout Orchestrator)"]
    Form["pages/ClaimInputForm.tsx (Claim Ingestion)"]
    Cards["components/AgentCard.tsx (Stage Execution Cards)"]
    Timeline["components/AuditTrail.tsx (Forensic Timeline)"]
    Gauge["components/ScoreGauge.tsx (Risk Visualizer)"]
    Chat["components/ChatBox.tsx (Auditor Copilot)"]
    Catalog["data/agents.ts (Agent Metadata)"]

    Dashboard --> Form
    Dashboard --> Cards
    Dashboard --> Timeline
    Dashboard --> Gauge
    Dashboard --> Chat
    Cards --> Catalog
```

---

## 2. File-by-File Technical Reference

### [`pages/AgenticDashboard.tsx`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/src/agentic/pages/AgenticDashboard.tsx)
- **Role:** Main container coordinating the claim intake form, live agent execution display, risk gauge, and audit trail timeline.

### [`pages/ClaimInputForm.tsx`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/src/agentic/pages/ClaimInputForm.tsx)
- **Role:** Interactive form component capturing continuous and categorical claim features.
- **Fields:** `claim_amount`, `patient_age`, `patient_income`, `claim_type`, `provider_specialty`, `cluster`, `submission_method`.

### [`components/AgentCard.tsx`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/src/agentic/components/AgentCard.tsx)
- **Role:** Visual status card for an individual autonomous agent in the pipeline (`ingestion`, `validation`, `risk-scorer`, `xai-explainer`).
- **States:** Pending, Processing (active spinning badge), Completed (check icon), Failed (error alert).

### [`components/AuditTrail.tsx`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/src/agentic/components/AuditTrail.tsx)
- **Role:** Vertical timeline component rendering an immutable, tamper-evident audit record of automated decisions.
- **Features:** Shows timestamps, agent IDs, and expandable feature attribution drawers.

### [`components/ScoreGauge.tsx`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/src/agentic/components/ScoreGauge.tsx)
- **Role:** Mathematical semi-circular SVG arc gauge visualizing fraud risk.
- **Formulation:** Maps risk score $s \in [0, 1]$ to angle $\theta = s \cdot 180^{\circ}$. Interpolates color through Emerald, Amber, Orange, and Crimson.

### [`components/ChatBox.tsx`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/src/agentic/components/ChatBox.tsx)
- **Role:** Conversational chat interface connecting to the healthcare fraud copilot.
- **Features:** Stateful chat history, typing indicators, auto-scroll to latest message.

### [`data/agents.ts`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/src/agentic/data/agents.ts)
- **Role:** Static catalog defining agent names, roles, icons, and capabilities.
