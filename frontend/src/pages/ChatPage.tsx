import { MessageText } from "../components/MessageText"
import { apiFetch as fetch } from "../lib/api"
import { formatTime } from "../lib/format"
import { useState, useRef, useEffect } from "react"
import { useAuth } from '../lib/auth'
import { ReviewExplanation } from '../components/ReviewExplanation'

interface ChatMessage {
  id: string
  role: "user" | "assistant"
  content: string
  timestamp: string
  target?: string
  source?: string
  latencyMs?: number
  responses?: Record<string, { title?: string; answer?: string }>
  explanationClaim?: Record<string,unknown>
  contextSource?: string
  decisionAudit?: any
  agentAudit?: any
}

export function ChatPage() {
  const {user}=useAuth()
  const [messages, setMessages] = useState<ChatMessage[]>([
    {
      id: "welcome",
      role: "assistant",
      content: "👋 **Welcome to the Healthcare Fraud Decision Intelligence Console!**\n\nI am your interactive research assistant, developed by student researchers **J. Ganesh**, **M. Jagadeshwar**, and **B. Varshith** at **IIIT Dharwad** under the guidance of **Prof. Ramesh Athe**.\n\nYou can ask me technical questions about our **4-paradigm architecture**, compare model benchmarks, query specific benchmark claim IDs (e.g. `BENCH-1001`, `BENCH-1002`), or test hypothetical clinical scenarios in real time.",
      timestamp: formatTime(new Date()),
      source: "system",
      responses: {
        guide: {
          title: "Quick Tips for Examiners & Auditors",
          answer: "Select a consulting paradigm on the left panel, or click one of the suggested query chips below to begin your analysis."
        }
      }
    }
  ])
  const [inputMessage, setInputMessage] = useState("")
  const [targetScope, setTargetScope] = useState<string>("all")
  const [isLoading, setIsLoading] = useState(false)
  const [claimIdContext, setClaimIdContext] = useState<string>("")
  const [attachClaimContext, setAttachClaimContext] = useState(false)
  const messagesEndRef = useRef<HTMLDivElement>(null)
  const requestEpoch=useRef(0),requestController=useRef<AbortController|null>(null)
  const [decisionProvider,setDecisionProvider]=useState('heuristic')
  const [decisionModel,setDecisionModel]=useState('respan/span-01-lite:free')
  useEffect(()=>{
    ++requestEpoch.current;requestController.current?.abort();setIsLoading(false)
    setMessages(current=>current.filter(message=>message.source==='system'))
    setInputMessage('');setClaimIdContext('');setAttachClaimContext(false)
    return ()=>{++requestEpoch.current;requestController.current?.abort()}
  },[user?.username])
  useEffect(()=>{
    ++requestEpoch.current;requestController.current?.abort();setIsLoading(false)
  },[attachClaimContext,claimIdContext,decisionProvider,decisionModel])

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" })
  }

  useEffect(() => {
    scrollToBottom()
  }, [messages, isLoading])

  const QUICK_PROMPTS = [
    {
      label: "🔍 Analyze BENCH-1002",
      prompt: "Analyze benchmark claim BENCH-1002. Explain its measured model outputs and study-rule flags, and distinguish them from verified clinical findings.",
      scope: "all"
    },
    {
      label: "📊 XGBoost vs. TabTransformer",
      prompt: "Compare the measured XGBoost and TabTransformer results for the same evaluation cohort. Discuss their limitations and distinguish internal validation from external evidence.",
      scope: "approach1"
    },
    {
      label: "⚠️ Autoencoder 2.99% F1 Failure",
      prompt: "Why did the unsupervised Autoencoder score only 2.99% F1 on this dataset? What did the student team learn from this?",
      scope: "approach2"
    },
    {
      label: "🛡️ Target Leakage Guard",
      prompt: "Explain why ClaimStatus was strictly excluded from all training features and how that prevents data leakage.",
      scope: "approach1"
    },
    {
      label: "⚖️ scale_pos_weight Math",
      prompt: "How does scale_pos_weight=15.67 mathematically rebalance XGBoost for 6.0% fraud prevalence?",
      scope: "approach1"
    },
    {
      label: "🕵️ Agent K 7-Tool Graph",
      prompt: "Walk through the 7 tools executed by Agent K during an autonomous investigation.",
      scope: "approach3"
    }
  ]

  const handleSendMessage = async (textToSend?: string, scopeOverride?: string, benchmarkReference?: string) => {
    const text = (textToSend || inputMessage).trim()
    if (!text || isLoading) return
    const requestedScope = scopeOverride || targetScope
    const ticket=++requestEpoch.current
    requestController.current?.abort()
    const controller=new AbortController();requestController.current=controller

    const userMsgId = `user-${Date.now()}`
    const userMessage: ChatMessage = {
      id: userMsgId,
      role: "user",
      content: text,
      timestamp: formatTime(new Date()),
      target: requestedScope
    }

    setMessages(prev => [...prev, userMessage])
    if (!textToSend) setInputMessage("")
    setIsLoading(true)

    const startTime = performance.now()

    try {
      const bodyPayload: Record<string, any> = {
        message: text,
        target: requestedScope,
        decision_options:{provider:decisionProvider,model:decisionProvider==='openrouter'?decisionModel:null,focus:'screening',allow_backup:false},
      }

      const reference = benchmarkReference || (attachClaimContext ? claimIdContext.trim() : '')
      if (reference) {
        if (/^\d+$/.test(reference) && Number.isSafeInteger(Number(reference)) && Number(reference) > 0) {
          bodyPayload.claim_id = Number(reference)
        } else if (/^BENCH-\d{4}$/.test(reference)) {
          const catalogResponse = await fetch('/api/benchmark/all',{signal:controller.signal})
          if (!catalogResponse.ok) throw new Error('Benchmark catalogue unavailable; no substitute claim used.')
          const catalog = await catalogResponse.json()
          const selected = Array.isArray(catalog) ? catalog.find((row: {claim_reference?: string}) => row.claim_reference === reference) : undefined
          if (!selected || !Number.isSafeInteger(selected.id)) throw new Error('Benchmark reference not found; no substitute claim used.')
          bodyPayload.claim_id = selected.id
        } else {
          throw new Error('Use a positive saved claim ID or an exact benchmark reference such as BENCH-1002.')
        }
      }

      const res = await fetch("/api/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(bodyPayload),signal:controller.signal,
      })

      const elapsed = Math.round(performance.now() - startTime)

      if (res.ok) {
        const data = await res.json()
        if(ticket!==requestEpoch.current||controller.signal.aborted)return
        const botMessage: ChatMessage = {
          id: `bot-${Date.now()}`,
          role: "assistant",
          content: data.reply || "All selected models processed your inquiry.",
          timestamp: formatTime(new Date()),
          target: requestedScope,
          source: data.source || "api-gateway",
          latencyMs: elapsed,
          responses: data.responses,
          explanationClaim:data.explanation_claim,contextSource:data.claim_context_source,
          decisionAudit:data.responses?.approach4?.decision_audit,agentAudit:data.responses?.approach3?.audit,
        }
        setMessages(prev => [...prev, botMessage])
      } else {
        const errData = await res.json().catch(() => ({}))
        if(ticket!==requestEpoch.current||controller.signal.aborted)return
        const errorMsg: ChatMessage = {
          id: `err-${Date.now()}`,
          role: "assistant",
          content: `⚠️ **Advisory Notice:** ${errData.error || errData.detail || "Unable to reach the decision service."}\n\n*Note:* The deterministic Clinical Heuristic Decision Engine is available on port 8001 if external LLM quotas are exhausted.`,
          timestamp: formatTime(new Date()),
          source: "offline-fallback",
          latencyMs: elapsed
        }
        setMessages(prev => [...prev, errorMsg])
      }
    } catch (error) {
      if(ticket!==requestEpoch.current||controller.signal.aborted)return
      const elapsed = Math.round(performance.now() - startTime)
      const errorMsg: ChatMessage = {
        id: `err-${Date.now()}`,
        role: "assistant",
        content: `⚠️ **Request notice:** ${error instanceof Error ? error.message : 'The local service did not respond.'}`,
        timestamp: formatTime(new Date()),
        source: "offline-policy",
        latencyMs: elapsed
      }
      setMessages(prev => [...prev, errorMsg])
    } finally {
      if(ticket===requestEpoch.current)setIsLoading(false)
    }
  }

  const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault()
      handleSendMessage()
    }
  }

  const clearChat = () => {
    ++requestEpoch.current;requestController.current?.abort();setIsLoading(false)
    setMessages([
      {
        id: "cleared-welcome",
        role: "assistant",
        content: "🧹 **Chat history cleared.** Ready for your next clinical query or technical investigation.",
        timestamp: formatTime(new Date()),
        source: "system"
      }
    ])
  }

  return (
    <div className="tab-pane active" style={{ maxWidth: "1380px", margin: "0 auto", paddingBottom: "2rem" }}>
      {/* Title Bar */}
      <div className="card" style={{ marginBottom: "1rem", padding: "1rem 1.25rem", borderLeft: "4px solid var(--accent)" }}>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: "0.5rem" }}>
          <div>
            <div style={{ display: "inline-block", background: "rgba(14, 165, 233, 0.12)", color: "var(--accent)", fontSize: "0.72rem", fontWeight: 700, padding: "0.15rem 0.5rem", borderRadius: "4px", marginBottom: "0.25rem" }}>
              MULTI-PARADIGM DECISION INTELLIGENCE
            </div>
            <h2 style={{ fontSize: "1.3rem", fontWeight: 800, margin: 0 }}>
              AI Fraud Adjudication & Research Chat Assistant
            </h2>
            <div style={{ fontSize: "0.8rem", color: "var(--text-muted)", marginTop: "0.2rem" }}>
              Research-service answers and labelled local fallbacks. Scores and narratives are study diagnostics for human review.
            </div>
          </div>
          <div style={{ display: "flex", gap: "0.5rem", alignItems: "center" }}>
            <span style={{ fontSize: "0.75rem", background: "rgba(34, 197, 94, 0.15)", color: "#22c55e", padding: "0.25rem 0.6rem", borderRadius: "12px", fontWeight: 600 }}>
              Research assistant
            </span>
            <button
              onClick={clearChat}
              className="btn btn-secondary"
              style={{ fontSize: "0.75rem", padding: "0.3rem 0.6rem" }}
              title="Clear conversational memory"
            >
              🧹 Clear History
            </button>
          </div>
        </div>
      </div>

      {/* Main Chat Layout: 2-Column Split */}
      <div className="assistant-layout">
        {/* Left Column: Scope & Controls */}
        <div style={{ display: "flex", flexDirection: "column", gap: "1rem" }}>
          <div className="card"><label htmlFor="chat-decision-provider">Decision source for attached claims</label>
            <select id="chat-decision-provider" value={decisionProvider} onChange={event=>setDecisionProvider(event.target.value)}>
              <option value="heuristic">Local review rules</option><option value="openrouter">Free OpenRouter Decisions</option>
            </select>
            {decisionProvider==='openrouter'&&<><label htmlFor="chat-decision-model">Free decision model</label><select id="chat-decision-model" value={decisionModel} onChange={event=>setDecisionModel(event.target.value)}>
              <option value="respan/span-01-lite:free">Respan Span-01 Lite (free)</option><option value="parallel/decisions-fast:free">Parallel Decisions Fast (free; check Model Status)</option></select>
              <p>Requires optional cloud consent and a configured key. Only de-identified aggregate signals leave this PC. A zero-price ceiling blocks paid routing; failures remain labelled local review.</p></>}
            <p>Attach a saved claim or select a benchmark to receive actual model explanations. General questions do not produce a claim score.</p>
          </div>
          {/* Consultation Scope Selector */}
          <div className="card" style={{ padding: "1rem" }}>
            <h4 style={{ fontSize: "0.88rem", fontWeight: 700, marginBottom: "0.6rem", display: "flex", alignItems: "center", gap: "0.4rem" }}>
              🎯 Target Paradigm Scope
            </h4>
            <div style={{ display: "flex", flexDirection: "column", gap: "0.4rem" }}>
              {[
                { id: "all", label: "🌐 All Paradigms Consensus", desc: "Synthesizes ML, DL, and Agent K" },
                { id: "approach1", label: "🌲 Approach 1: Classical ML", desc: "XGBoost, Random Forest, XAI" },
                { id: "approach2", label: "🧠 Approach 2: Deep Learning", desc: "TabTransformer, CNN-1D, MLP" },
                { id: "approach3", label: "🕵️ Approach 3: Agent K Graph", desc: "7-tool audit trail & counterfactuals" },
                { id: "approach4", label: "⚖️ Tier-2 Decision Model", desc: "OpenRouter LLM & SIU next-steps" }
              ].map(opt => (
                <label
                  key={opt.id}
                  style={{
                    display: "flex",
                    alignItems: "flex-start",
                    gap: "0.5rem",
                    padding: "0.5rem",
                    borderRadius: "6px",
                    background: targetScope === opt.id ? "rgba(14, 165, 233, 0.1)" : "var(--surface)",
                    border: targetScope === opt.id ? "1px solid var(--accent)" : "1px solid var(--border)",
                    cursor: "pointer",
                    fontSize: "0.78rem"
                  }}
                >
                  <input
                    type="radio"
                    name="targetScope"
                    value={opt.id}
                    checked={targetScope === opt.id}
                    onChange={() => {++requestEpoch.current;requestController.current?.abort();setIsLoading(false);setTargetScope(opt.id)}}
                    style={{ marginTop: "0.15rem" }}
                  />
                  <div>
                    <div style={{ fontWeight: 600, color: targetScope === opt.id ? "var(--accent)" : "var(--text)" }}>
                      {opt.label}
                    </div>
                    <div style={{ fontSize: "0.72rem", color: "var(--text-muted)" }}>
                      {opt.desc}
                    </div>
                  </div>
                </label>
              ))}
            </div>
          </div>

          {/* Dynamic Claim Context Injector */}
          <div className="card" style={{ padding: "1rem" }}>
            <h4 style={{ fontSize: "0.88rem", fontWeight: 700, marginBottom: "0.4rem" }}>
              📎 Dynamic Claim Context
            </h4>
            <div style={{ fontSize: "0.75rem", color: "var(--text-muted)", marginBottom: "0.6rem" }}>
              Attach a saved claim ID or synthetic benchmark reference to use its tabular study inputs. These records contain no verified clinical diagnosis.
            </div>

            <label style={{ display: "flex", alignItems: "center", gap: "0.4rem", fontSize: "0.78rem", cursor: "pointer", marginBottom: "0.5rem" }}>
              <input
                type="checkbox"
                checked={attachClaimContext}
                onChange={e => setAttachClaimContext(e.target.checked)}
              />
              <span>Attach Claim ID to Queries</span>
            </label>

            {attachClaimContext && (
              <div style={{ display: "flex", gap: "0.4rem" }}>
                <input
                  type="text"
                  placeholder="e.g. BENCH-1002 or a saved claim ID"
                  value={claimIdContext}
                  onChange={e => setClaimIdContext(e.target.value)}
                  style={{ fontSize: "0.8rem", padding: "0.3rem 0.5rem", width: "100%" }}
                />
                <button
                  type="button"
                  onClick={() => setClaimIdContext("938")}
                  className="btn btn-secondary"
                  style={{ fontSize: "0.72rem", padding: "0.3rem 0.5rem", whiteSpace: "nowrap" }}
                >
                  Pediatric #938
                </button>
              </div>
            )}
          </div>

          {/* Suggested Quick Inquiries */}
          <div className="card" style={{ padding: "1rem" }}>
            <h4 style={{ fontSize: "0.88rem", fontWeight: 700, marginBottom: "0.5rem" }}>
              💡 Quick Research Prompts
            </h4>
            <div style={{ display: "flex", flexDirection: "column", gap: "0.35rem" }}>
              {QUICK_PROMPTS.map((qp, i) => (
                <button
                  key={i}
                  onClick={() => {
                    setTargetScope(qp.scope)
                    handleSendMessage(qp.prompt, qp.scope, qp.label.includes('BENCH-1002') ? 'BENCH-1002' : undefined)
                  }}
                  className="inner-tab"
                  style={{
                    textAlign: "left",
                    padding: "0.4rem 0.6rem",
                    fontSize: "0.75rem",
                    fontWeight: 500,
                    borderRadius: "4px",
                    display: "block"
                  }}
                >
                  {qp.label}
                </button>
              ))}
            </div>
          </div>
        </div>

        {/* Right Column: Chat Stream & Message Input */}
        <div className="card" style={{ padding: "1rem", display: "flex", flexDirection: "column", minHeight: "680px", maxHeight: "780px" }}>
          {/* Message Thread Scroll Area */}
          <div style={{ flex: 1, overflowY: "auto", paddingRight: "0.5rem", display: "flex", flexDirection: "column", gap: "1rem" }}>
            {messages.map(msg => (
              <div
                key={msg.id}
                style={{
                  display: "flex",
                  flexDirection: "column",
                  alignItems: msg.role === "user" ? "flex-end" : "flex-start"
                }}
              >
                {/* Meta header */}
                <div style={{ fontSize: "0.72rem", color: "var(--text-muted)", marginBottom: "0.2rem", display: "flex", gap: "0.4rem", alignItems: "center" }}>
                  <strong>{msg.role === "user" ? "Investigator (You)" : "Healthcare AI System"}</strong>
                  <span>· {msg.timestamp}</span>
                  {msg.latencyMs && (
                    <span style={{ background: "rgba(14, 165, 233, 0.12)", color: "var(--accent)", padding: "0.1rem 0.35rem", borderRadius: "3px", fontSize: "0.68rem" }}>
                      ⚡ {msg.latencyMs}ms
                    </span>
                  )}
                  {msg.source && (
                    <span style={{ fontSize: "0.68rem", opacity: 0.8 }}>
                      [{msg.source}]
                    </span>
                  )}
                  {msg.explanationClaim&&<ReviewExplanation claim={msg.explanationClaim} decision={msg.decisionAudit}
                    agentAudit={msg.agentAudit} source={msg.contextSource}/>}
                </div>

                {/* Message Bubble */}
                <div
                  style={{
                    maxWidth: "88%",
                    padding: "0.85rem 1rem",
                    borderRadius: "8px",
                    background: msg.role === "user" ? "var(--accent)" : "var(--surface)",
                    color: msg.role === "user" ? "#ffffff" : "var(--text)",
                    border: msg.role === "user" ? "none" : "1px solid var(--border)",
                    fontSize: "0.85rem",
                    lineHeight: 1.55,
                    whiteSpace: "pre-wrap"
                  }}
                >
                  {(msg.source === 'system' || !msg.responses || Object.keys(msg.responses).length === 0) && <MessageText text={msg.content} />}

                  {/* Multi-paradigm breakdown sub-cards */}
                  {msg.responses && Object.keys(msg.responses).length > 0 && (
                    <div style={{ marginTop: "0.75rem", paddingTop: "0.75rem", borderTop: "1px solid rgba(255, 255, 255, 0.15)", display: "flex", flexDirection: "column", gap: "0.5rem" }}>
                      {Object.entries(msg.responses).map(([k, val]) => (
                        <div key={k} style={{ background: "rgba(0, 0, 0, 0.08)", padding: "0.5rem 0.75rem", borderRadius: "6px", fontSize: "0.78rem" }}>
                          <strong style={{ color: "var(--accent)" }}>{val.title || k}:</strong>
                          <div style={{ marginTop: "0.2rem", opacity: 0.9 }}>{val.answer}</div>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              </div>
            ))}

            {isLoading && (
              <div style={{ display: "flex", alignItems: "center", gap: "0.5rem", color: "var(--text-muted)", fontSize: "0.8rem", padding: "0.5rem" }}>
                <span className="spinner" style={{ width: "16px", height: "16px", border: "2px solid var(--accent)", borderTopColor: "transparent", borderRadius: "50%", animation: "spin 0.8s linear infinite" }} />
                <span>Consulting multi-paradigm neural models and clinical policy rules...</span>
              </div>
            )}
            <div ref={messagesEndRef} />
          </div>

          {/* Input Box Area */}
          <div style={{ marginTop: "1rem", paddingTop: "0.75rem", borderTop: "1px solid var(--border)" }}>
            <div style={{ display: "flex", gap: "0.5rem" }}>
              <textarea
                value={inputMessage}
                onChange={e => setInputMessage(e.target.value)}
                onKeyDown={handleKeyDown}
                placeholder="Ask about a claim (e.g. 'Analyze claim 938'), model architecture, or XAI attributions... (Enter to send)"
                rows={2}
                style={{
                  flex: 1,
                  resize: "none",
                  fontSize: "0.85rem",
                  padding: "0.6rem 0.8rem",
                  borderRadius: "6px",
                  border: "1px solid var(--border)",
                  background: "var(--input-bg, #ffffff)",
                  color: "var(--text)"
                }}
              />
              <button
                onClick={() => handleSendMessage()}
                disabled={isLoading || !inputMessage.trim()}
                className="btn btn-primary"
                style={{ padding: "0 1.25rem", fontSize: "0.85rem", display: "flex", alignItems: "center", gap: "0.4rem" }}
              >
                <span>Send</span>
                <span>➤</span>
              </button>
            </div>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginTop: "0.35rem", fontSize: "0.72rem", color: "var(--text-muted)" }}>
              <span>Target: <strong>{targetScope.toUpperCase()}</strong> {attachClaimContext && claimIdContext ? `· Claim: #${claimIdContext}` : ""}</span>
              <span>Press <strong>Enter</strong> to submit · <strong>Shift+Enter</strong> for newline</span>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}
