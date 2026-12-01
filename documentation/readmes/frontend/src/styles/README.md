# Modular CSS Design System (`frontend/src/styles/`)

## 1. Directory Overview & Design Philosophy

The application styles are organized into a modular, maintainable CSS architecture that avoids monolithic files and runtime CSS-in-JS performance penalties.

```mermaid
flowchart TD
    StylesMaster["src/styles.css (Master Import)"]
    Base["styles/base.css (Variables, Reset, Typography)"]
    Layout["styles/layout.css (Shell, Header, Grids, Cards)"]
    Forms["styles/forms.css (Inputs, Selects, Buttons)"]
    Chat["styles/chat.css (Bubbles, Avatars, Inputs)"]
    Responsive["styles/responsive.css (Media Queries)"]

    StylesMaster --> Base
    StylesMaster --> Layout
    StylesMaster --> Forms
    StylesMaster --> Chat
    StylesMaster --> Responsive
```

---

## 2. File-by-File Technical Reference

### [`base.css`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/src/styles/base.css)
- **CSS Variables & Color Tokens:** Defines primary brand colors, background surfaces, borders, risk indicators, and text colors for both light and dark themes.
  - `--primary`: Brand teal/blue (`#0EA5E9`).
  - `--risk-low`: Emerald green (`#10B981`).
  - `--risk-medium`: Amber yellow (`#F59E0B`).
  - `--risk-high`: Burnt orange (`#EA580C`).
  - `--risk-critical`: Crimson red (`#EF4444`).
- **Typography:** Sets font families (`Inter`, system sans-serif, and `Roboto Mono` for numbers and code).
- **CSS Reset:** Standard box-sizing (`border-box`), margin resets, and root line-heights.

### [`layout.css`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/src/styles/layout.css)
- **Application Shell:** `.app-shell`, `.app-header`, `.page-content`.
- **Navigation Tabs:** `.nav-tabs`, `.nav-tab`, `.nav-tab.active`.
- **Card Grids:** `.cards-grid`, `.metric-card`, `.feature-card`, `.panel-container`.

### [`forms.css`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/src/styles/forms.css)
- **Form Controls:** `.form-group`, `.form-label`, `.form-input`, `.form-select`.
- **Buttons:** `.btn-primary`, `.btn-secondary`, `.btn-preset`.
- **Validation Feedback:** Styles for invalid inputs, disabled states, and error banners.

### [`chat.css`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/src/styles/chat.css)
- **Chat Layout:** `.chat-container`, `.chat-messages`, `.chat-input-row`.
- **Message Bubbles:** `.message-user`, `.message-assistant`, `.message-timestamp`, `.typing-indicator`.

### [`responsive.css`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/src/styles/responsive.css)
- **Desktop Breakpoint ($\ge 1200\text{px}$):** Multi-column grid layouts with side-by-side forms and gauge visualizations.
- **Tablet Breakpoint ($768\text{px} - 1199\text{px}$):** 2-column stacked card layouts.
- **Mobile Breakpoint ($< 768\text{px}$):** Single-column stacked layouts with full-width buttons and touch-friendly controls.
