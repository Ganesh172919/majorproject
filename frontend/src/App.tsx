import { RateLimitNotice } from "./components/RateLimitNotice"
import { lazy, Suspense, useEffect, useState, type KeyboardEvent } from "react"
const HomePage = lazy(() => import("./pages/HomePage").then(module => ({ default: module.HomePage })))
const DLPage = lazy(() => import("./pages/DLPage").then(module => ({ default: module.DLPage })))
const ClassicalMLPage = lazy(() => import("./pages/ClassicalMLPage").then(module => ({ default: module.ClassicalMLPage })))
const AgenticPage = lazy(() => import("./pages/AgenticPage").then(module => ({ default: module.AgenticPage })))
const DecisionPage = lazy(() => import("./pages/DecisionPage").then(module => ({ default: module.DecisionPage })))
const ResearchPage = lazy(() => import("./pages/ResearchPage").then(module => ({ default: module.ResearchPage })))
const HowToUsePage = lazy(() => import("./pages/HowToUsePage").then(module => ({ default: module.HowToUsePage })))
const ChatPage = lazy(() => import("./pages/ChatPage").then(module => ({ default: module.ChatPage })))
const AuthPage = lazy(() => import("./pages/AuthPage").then(module => ({ default: module.AuthPage })))
const PreventionPage = lazy(() => import("./pages/PreventionPage").then(module => ({ default: module.PreventionPage })))
const EvidenceExplorerPage = lazy(() => import('./pages/EvidenceExplorerPage').then(module => ({default:module.EvidenceExplorerPage})))
const ModelStatusPage = lazy(() => import('./pages/ModelStatusPage').then(module => ({default:module.ModelStatusPage})))
const ReviewQueuePage=lazy(()=>import('./pages/ReviewQueuePage').then(module=>({default:module.ReviewQueuePage})))
const DocumentChecksPage=lazy(()=>import('./pages/DocumentChecksPage').then(module=>({default:module.DocumentChecksPage})))
const ClaimLineagePage=lazy(()=>import('./pages/ClaimLineagePage').then(module=>({default:module.ClaimLineagePage})))
const ClaimIntakePage=lazy(()=>import('./pages/ClaimIntakePage').then(module=>({default:module.ClaimIntakePage})))
const PublicCasePage=lazy(()=>import('./pages/PublicCasePage').then(module=>({default:module.PublicCasePage})))
import { ExecutionLog } from "./components/ExecutionLog"
import { AuthPanel } from "./components/AuthPanel"
import { PageBoundary } from "./components/PageBoundary"
import { refreshAuth, useAuth } from "./lib/auth"
import { ChatBox } from "./agentic/components/ChatBox"
import projectMark from "../../Approch-1/webapp/static/project-mark.svg"

const PrivacyPage = lazy(() => import("./pages/PrivacyPage").then(module => ({ default: module.PrivacyPage })))

type Tab = "privacy" | "home" | "guide" | "classical" | "dl" | "agentic" | "decision" | "prevention" | "research" | "chat" | "auth" | "explorer" | "model-status" | "review-queue" | "documents" | "lineage" | "intake" | "public-case"

const TABS: { id: Tab; label: string }[] = [
  { id: "home",      label: "Overview" },
  { id: "guide",     label: "How to Use" },
  { id: "classical", label: "Classical ML" },
  { id: "dl",        label: "Deep Learning" },
  { id: "agentic",   label: "Agentic AI" },
  { id: "decision",  label: "Decision Model" },
  {id:'public-case',label:'Public Case Audit'},
  { id: "prevention",label: "Fraud Workbench" },
  {id:'intake',label:'Claim Intake'},
  {id:'review-queue',label:'Review Queue'},
  {id:'lineage',label:'Claim Lineage'},
  {id:'documents',label:'Document Checks'},
  { id: 'explorer', label: 'Evidence Explorer' },
  { id: 'model-status', label: 'Model Status' },
  { id: "research",  label: "Research & Viva" },
  { id: "chat",      label: "AI Assistant" },
  { id: "auth",      label: "Auth / History" },
]

export function App() {
  const { user } = useAuth()
  useEffect(() => { void refreshAuth() }, [])
  const [activeTab, setActiveTab] = useState<Tab>(() => {
    const param = new URLSearchParams(window.location.search).get("tab") as Tab
    return ["privacy", "home", "guide", "classical", "dl", "agentic", "decision", "prevention", "research", "chat", "auth", "explorer", "model-status", "review-queue", "documents", "lineage", "intake", "public-case"].includes(param) ? param : "home"
  })
  useEffect(() => {
    document.getElementById(`nav-${activeTab}`)?.scrollIntoView({ block: 'nearest', inline: 'nearest' })
  }, [activeTab])
  const navigate = (tab: Tab) => {
    setActiveTab(tab)
    const url = new URL(window.location.href)
    url.searchParams.set('tab', tab)
    if (url.href !== window.location.href) window.history.pushState({}, '', url)
  }
  const moveTabFocus = (event: KeyboardEvent<HTMLButtonElement>, index: number) => {
    const next = event.key === 'Home' ? 0 : event.key === 'End' ? TABS.length - 1
      : event.key === 'ArrowRight' ? (index + 1) % TABS.length
      : event.key === 'ArrowLeft' ? (index + TABS.length - 1) % TABS.length : null
    if (next === null) return
    event.preventDefault()
    navigate(TABS[next].id)
    document.getElementById(`nav-${TABS[next].id}`)?.focus()
  }
  useEffect(() => {
    const onBack = () => {
      const tab = new URLSearchParams(window.location.search).get('tab') as Tab
      setActiveTab((tab === 'privacy' || TABS.some(item => item.id === tab)) ? tab : 'home')
    }
    window.addEventListener('popstate', onBack)
    return () => window.removeEventListener('popstate', onBack)
  }, [])
  const [chatOpen, setChatOpen] = useState(() => {
    return new URLSearchParams(window.location.search).get("chat") === "open"
  })

  return (
    <div className="app-shell">
      {/* Header */}
      <header className="app-header">
        <div className="header-inner">
          <a className="logo" href="#" onClick={event => { event.preventDefault(); navigate("home") }}>
            <img className="logo-icon" src={projectMark} alt="Claim Fraud Lab" width="40" height="40" />
            <div>
              <div className="logo-text">Fraud Intelligence</div>
              <div className="logo-sub">Major Project · 2026</div>
            </div>
          </a>
          <nav className="nav-tabs" role="tablist" aria-label="Main navigation">
            {TABS.map((t, index) => (
              <button
                key={t.id}
                id={`nav-${t.id}`}
                className={`nav-tab ${activeTab === t.id ? "active" : ""}`}
                onClick={() => navigate(t.id)}
                onKeyDown={event => moveTabFocus(event, index)}
                tabIndex={activeTab === t.id || (activeTab === 'privacy' && index === 0) ? 0 : -1}
                role="tab" aria-selected={activeTab === t.id}
                aria-controls={`panel-${t.id}`}
                aria-current={activeTab === t.id ? "page" : undefined}
              >
                {t.label}
              </button>
            ))}
          </nav>
          <AuthPanel compact={true} onNavigateAuth={() => navigate("auth")} />
        </div>
      </header>

      {/* Page content */}
      <main>
        <div className="page-content">
          <RateLimitNotice />
          <div id={`panel-${activeTab}`} role={activeTab === 'privacy' ? 'region' : 'tabpanel'} aria-label={activeTab === 'privacy' ? 'Privacy notice' : undefined} aria-labelledby={activeTab === 'privacy' ? undefined : `nav-${activeTab}`} tabIndex={0}>
          <PageBoundary key={activeTab}><Suspense fallback={<p role="status">Loading page…</p>}>
          {activeTab === "home"      && <HomePage onNavigate={tab => navigate(tab as Tab)} />}
          {activeTab === "guide"     && <HowToUsePage onNavigate={tab => navigate(tab as Tab)} />}
          {activeTab === "classical" && <ClassicalMLPage />}
          {activeTab === "dl"        && <DLPage />}
          {activeTab === "agentic"   && <AgenticPage />}
          {activeTab === "decision"  && <DecisionPage />}
          {activeTab==='public-case'&&<PublicCasePage/>}
          {activeTab === "prevention" && <PreventionPage />}
          {activeTab==='review-queue'&&<ReviewQueuePage/>}
          {activeTab==='lineage'&&<ClaimLineagePage/>}
          {activeTab==='intake'&&<ClaimIntakePage/>}
          {activeTab==='documents'&&<DocumentChecksPage/>}
          {activeTab === 'explorer' && <EvidenceExplorerPage/>}
          {activeTab === 'model-status' && <ModelStatusPage/>}
          {activeTab === "research"  && <ResearchPage />}
          {activeTab === "chat"      && <ChatPage />}
          {activeTab === "auth"      && <AuthPage />}
          {activeTab === "privacy" && <PrivacyPage />}
          </Suspense></PageBoundary>
          </div>
          <footer className="app-footer"><button className="auth-btn" onClick={() => navigate("privacy")}>Privacy notice (draft)</button></footer>
          <ExecutionLog />
          <ChatBox open={chatOpen} onOpenChange={setChatOpen} />
        </div>
      </main>
    </div>
  )
}
