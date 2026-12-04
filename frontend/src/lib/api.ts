export interface ApiOptions extends RequestInit { timeoutMs?: number }
const publicCache = new Map<string, { at: number; response: Response }>()
const friendlyErrors: Record<string, string> = {
  RATE_LIMITED: 'Request limit reached. Wait for the retry countdown before trying again.',
  BUSY: 'The service is busy. Retry shortly.', ACCOUNT_SERVICE_UNAVAILABLE: 'The account service is temporarily unavailable.',
  INVALID_MONEY_VALUE: 'Enter a finite rupee amount using digits, optional commas and decimals.',
}
export function clearApiCache() { publicCache.clear() }
export function apiErrorMessage(data: any, fallback = 'The request could not be completed'): string {
  if (typeof data?.error === 'string') return data.error
  if (typeof data?.detail === 'string') return data.detail
  if (Array.isArray(data?.detail)) return data.detail.map((item: any) =>
    `${Array.isArray(item.loc) ? item.loc.slice(1).join('.') : 'Input'}: ${typeof item.msg === 'string' ? item.msg : 'Invalid value'}`).join('; ')
  return fallback
}
/** All transport reaches the current global fetch, including ExecutionLog's wrapper. */
export async function apiFetch(input: RequestInfo | URL, options: ApiOptions = {}): Promise<Response> {
  const { timeoutMs, ...init } = options
  const url = new URL(input instanceof Request ? input.url : String(input), globalThis.location?.href ?? 'http://localhost/')
  const method = (init.method ?? (input instanceof Request ? input.method : 'GET')).toUpperCase()
  const cacheable = method === 'GET' && (url.pathname === '/api/config' || url.pathname.startsWith('/api/results/') || url.pathname === '/api/decision/models')
  const key = url.href
  const cached = publicCache.get(key)
  if (cacheable && cached && Date.now() - cached.at < 300000) return cached.response.clone()
  const llm = ['/api/chat', '/api/decision/custom', '/api/agentic/investigate'].includes(url.pathname)
  const deadline = AbortSignal.timeout(timeoutMs ?? (llm ? 50000 : 20000))
  let response: Response
  try {
    response = await globalThis.fetch(input, { ...init, credentials: 'same-origin',
      signal: init.signal ? AbortSignal.any([init.signal, deadline]) : deadline })
  } catch (error) {
    if (deadline.aborted) throw new Error('The request timed out. Retry when the service is available.')
    throw error
  }
  if (cacheable && response.ok) {
    // Detach cached bytes from the originating request's AbortSignal. A tab or
    // auth change can otherwise abort a cached clone while another consumer
    // is reading it, poisoning this public cache until its TTL expires.
    const body = await response.arrayBuffer()
    response = new Response(body, {status:response.status,statusText:response.statusText,headers:response.headers})
    if (publicCache.size >= 32) publicCache.delete(publicCache.keys().next().value!)
    publicCache.set(key, { at: Date.now(), response: response.clone() })
  }
  if (!response.ok && response.headers.get('content-type')?.includes('application/json')) {
    const data = await response.clone().json().catch(() => null)
    if (data && typeof data === 'object') {
      if (response.status === 429 && typeof window !== 'undefined') {
        const seconds = Number(response.headers.get('retry-after') ?? data.retry_after_s ?? 60)
        window.dispatchEvent(new CustomEvent('api-rate-limit', { detail: Date.now() + (Number.isFinite(seconds) ? seconds : 60) * 1000 }))
      }
      if (friendlyErrors[data.error_code]) {
        response = new Response(JSON.stringify({ ...data, error: friendlyErrors[data.error_code] }), {
          status: response.status, statusText: response.statusText, headers: response.headers,
        })
      }
    }
  }
  return response
}

export async function compareModels(family: 'ml' | 'dl', claim: Record<string, unknown>, roster: readonly string[]) {
  const init = { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(claim) }
  const response = await apiFetch(`/api/${family}/compare`, init)
  if (response.status === 404) {
    const rows = await Promise.all(roster.map(async model => {
      const started = performance.now()
      const single = await apiFetch(`/api/${family}/predict?model=${encodeURIComponent(model)}`, init)
      const data = await single.json()
      if (!single.ok) throw new Error(typeof data.detail === 'string' ? data.detail : data.error ?? 'Model comparison failed')
      return { ...data, latency_ms: performance.now() - started }
    }))
    return { results: rows, warnings: rows[0]?.input_warnings ?? [], timingScope: 'Browser request time (compatibility fallback)' }
  }
  const data = await response.json()
  if (!response.ok) throw new Error(typeof data.detail === 'string' ? data.detail : data.error ?? 'Model comparison failed')
  if (!Array.isArray(data.results) || data.results.length !== roster.length || roster.some(model => !data.results.some((row: any) => row.model_name === model))) {
    throw new Error('The comparison response did not contain the complete model roster')
  }
  return { results: data.results as any[], warnings: data.input_warnings ?? [], timingScope: 'Server model inference time; transport is excluded' }
}

export type ChatRole = "user" | "assistant"

export interface ChatMessage {
  role: ChatRole
  content: string
}

export interface ClaimPayload {
  claim_amount: number
  patient_age: number
  patient_income: number
  claim_type: string
  provider_specialty: string
  cluster: number
  submission_method: string
  diagnosis_codes: string[]
  procedure_codes: string[]
}

export interface AuditTrailEntry {
  agent: string
  status?: string
  timestamp?: string
  score?: number
  details?: Record<string, unknown>
  [key: string]: unknown
}

export interface PredictionResult {
  prediction: string
  fraud_score: number
  model_name?: string
  feature_count?: number
  agent_id?: string
  audit_trail?: AuditTrailEntry[]
}

interface JsonRecord {
  [key: string]: unknown
}

async function postJson<T>(
  url: string,
  body: unknown,
  timeoutMs: number,
): Promise<T> {
  const controller = new AbortController()
  let timedOut = false
  const timer = window.setTimeout(() => {
    timedOut = true
    controller.abort()
  }, timeoutMs)

  try {
    const response = await apiFetch(url, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
      signal: controller.signal,
    })

    const text = await response.text()
    let data: unknown = null
    if (text) {
      try {
        data = JSON.parse(text)
      } catch {
        data = null
      }
    }

    if (!response.ok) {
      const message =
        data && typeof data === "object" && "error" in data
          ? String((data as JsonRecord).error)
          : `The API request failed with status ${response.status}.`
      throw new Error(message)
    }

    return data as T
  } catch (error) {
    if (timedOut) {
      throw new Error("The request timed out. Please try again.")
    }
    throw error
  } finally {
    window.clearTimeout(timer)
  }
}

export async function predictClaim(payload: ClaimPayload): Promise<PredictionResult> {
  const data = await postJson<unknown>("/agentic/predict", payload, 20_000)

  if (
    !data ||
    typeof data !== "object" ||
    !("prediction" in data) ||
    !("fraud_score" in data)
  ) {
    throw new Error("The prediction API returned an unexpected response.")
  }

  const record = data as JsonRecord
  return {
    ...(record as unknown as PredictionResult),
    prediction: String(record.prediction),
    fraud_score: Number(record.fraud_score),
    audit_trail: Array.isArray(record.audit_trail)
      ? (record.audit_trail as AuditTrailEntry[])
      : [],
  }
}

export async function sendChatMessage(
  message: string,
  history: ChatMessage[],
): Promise<string> {
  const data = await postJson<unknown>(
    "/api/chat",
    {
      message,
      history: history.slice(-6).map(({ role, content }) => ({ role, content })),
    },
    50_000,
  )

  if (!data || typeof data !== "object" || !("reply" in data)) {
    throw new Error("The assistant returned an unexpected response.")
  }

  const reply = String((data as JsonRecord).reply ?? "").trim()
  if (!reply) {
    throw new Error("The assistant returned an empty response.")
  }
  return reply
}

export interface AssistantTurn {
  reply:string
  source?:string
  explanation_claim?:Record<string,unknown>
  claim_context_source?:string
  responses?:Record<string,any>
}

export async function sendChatTurn(message:string,claimReference=''):Promise<AssistantTurn> {
  const reference=claimReference.trim()
  let claimId:number|undefined
  if(reference){
    if(/^[1-9][0-9]*$/.test(reference)&&Number.isSafeInteger(Number(reference)))claimId=Number(reference)
    else if(/^BENCH-[0-9]{4}$/.test(reference)){
      const response=await apiFetch('/api/benchmark/all')
      if(!response.ok)throw new Error('Benchmark catalogue unavailable; no substitute claim used.')
      const rows=await response.json(),row=Array.isArray(rows)?rows.find(r=>r.claim_reference===reference):null
      if(!Number.isSafeInteger(row?.id))throw new Error('Benchmark reference not found; no substitute claim used.')
      claimId=row.id
    }else throw new Error('Use a positive saved claim ID or an exact benchmark reference such as BENCH-1002.')
  }
  const result=await postJson<AssistantTurn>('/api/chat',{message,target:'all',...(claimId?{claim_id:claimId}:{})},50000)
  if(typeof result?.reply!=='string'||!result.reply.trim())throw new Error('The assistant returned an empty response.')
  return result
}

export async function checkApiHealth(): Promise<boolean> {
  const controller = new AbortController()
  const timer = window.setTimeout(() => controller.abort(), 5_000)

  try {
    const response = await apiFetch("/api/health", {
      signal: controller.signal,
      cache: "no-store",
    })
    return response.ok
  } catch {
    return false
  } finally {
    window.clearTimeout(timer)
  }
}

export function normalizeFraudScore(score: number): number {
  if (!Number.isFinite(score)) return 0
  const percent = score <= 1 ? score * 100 : score
  return Math.min(100, Math.max(0, percent))
}

export function getErrorMessage(error: unknown): string {
  if (error instanceof Error) {
    if (
      error.name === "TypeError" &&
      /fetch|network|failed to fetch/i.test(error.message)
    ) {
      return "Cannot reach the API. Make sure the Node server is running on port 3000."
    }
    return error.message
  }
  return "Something went wrong. Please try again."
}
