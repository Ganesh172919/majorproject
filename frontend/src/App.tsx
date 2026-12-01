import { useEffect, useState } from "react"
import { HomePage } from "./pages/HomePage"
import { DLPage } from "./pages/DLPage"
import { ClassicalMLPage } from "./pages/ClassicalMLPage"
import { AgenticPage } from "./pages/AgenticPage"
import { DecisionPage } from "./pages/DecisionPage"
import { ResearchPage } from "./pages/ResearchPage"
import { HowToUsePage } from "./pages/HowToUsePage"
import { ChatPage } from "./pages/ChatPage"
import { AuthPage } from "./pages/AuthPage"
import { ExecutionLog } from "./components/ExecutionLog"
import { AuthPanel } from "./components/AuthPanel"
import { refreshAuth, useAuth } from "./lib/auth"
import { ChatBox } from "./agentic/components/ChatBox"
import projectMark from "../../Approch-1/webapp/static/project-mark.svg"

type Tab = "home" | "guide" | "classical" | "dl" | "agentic" | "decision" | "research" | "chat" | "auth"

const TABS: { id: Tab; label: string }[] = [
  { id: "home",      label: "Overview" },
  { id: "guide",     label: "How to Use" },
  { id: "classical", label: "Classical ML" },
  { id: "dl",        label: "Deep Learning" },
  { id: "agentic",   label: "Agentic AI" },
  { id: "decision",  label: "Decision Model" },
  { id: "research",  label: "Research & Viva" },
  { id: "chat",      label: "AI Assistant" },
  { id: "auth",      label: "Auth / History" },
]

export function App() {
  const { user } = useAuth()
  useEffect(() => { void refreshAuth() }, [])
  const [activeTab, setActiveTab] = useState<Tab>(() => {
    const param = new URLSearchParams(window.location.search).get("tab") as Tab
    return ["home", "guide", "classical", "dl", "agentic", "decision", "research", "chat", "auth"].includes(param) ? param : "home"
  })
  const [chatOpen, setChatOpen] = useState(() => {
    return new URLSearchParams(window.location.search).get("chat") === "open"
  })

  return (
    <div className="app-shell">
      {/* Header */}
      <header className="app-header">
        <div className="header-inner">
          <a className="logo" href="#" onClick={() => setActiveTab("home")}>
            <img className="logo-icon" src={projectMark} alt="Claim Fraud Lab" width="40" height="40" />
            <div>
              <div className="logo-text">Fraud Intelligence</div>
              <div className="logo-sub">Mini-Project 2 · 2026</div>
            </div>
          </a>
          <nav className="nav-tabs" aria-label="Main navigation">
            {TABS.map(t => (
              <button
                key={t.id}
                id={`nav-${t.id}`}
                className={`nav-tab ${activeTab === t.id ? "active" : ""}`}
                onClick={() => setActiveTab(t.id)}
                aria-current={activeTab === t.id ? "page" : undefined}
              >
                {t.label}
              </button>
            ))}
          </nav>
          <AuthPanel compact={true} onNavigateAuth={() => setActiveTab("auth")} />
        </div>
      </header>

      {/* Page content */}
      <main>
        <div className="page-content">
          {activeTab === "home"      && <HomePage onNavigate={tab => setActiveTab(tab as Tab)} />}
          {activeTab === "guide"     && <HowToUsePage onNavigate={tab => setActiveTab(tab as Tab)} />}
          {activeTab === "classical" && <ClassicalMLPage />}
          {activeTab === "dl"        && <DLPage />}
          {activeTab === "agentic"   && <AgenticPage />}
          {activeTab === "decision"  && <DecisionPage />}
          {activeTab === "research"  && <ResearchPage />}
          {activeTab === "chat"      && <ChatPage />}
          {activeTab === "auth"      && <AuthPage />}
          <ExecutionLog />
          <ChatBox open={chatOpen} onOpenChange={setChatOpen} />
        </div>
      </main>
    </div>
  )
}
