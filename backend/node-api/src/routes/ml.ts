/** Bounded model/portal proxies and mtime-cached aggregate evidence. */
import { Router, type Request, type Response } from 'express'
import path from 'node:path'
import { access } from 'node:fs/promises'
import { fileURLToPath } from 'node:url'
import { requireAuth } from './auth.js'
import { upstreamFetch } from '../shared/upstream.js'
import { metricsJson } from '../shared/metricsFiles.js'
import { inferenceLimit, decisionLimit, batchLimit } from '../shared/rateLimits.js'
import { requestToUnits, responseToInr, inputWarnings, stripModelMetadata, inrPerModelUnit, type MoneyResponseKind } from '../shared/currency.js'

const router = Router()
const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../../../../')
const DL_FILES: Record<string, string> = { mlp: 'mlp_metrics.json', residualmlp: 'residualmlp_metrics.json', cnn1d: 'cnn1d_metrics.json', tabtransformer: 'tabtransformer_metrics.json', autoencoder: 'autoencoder_metrics.json' }
const encode = (value: unknown) => encodeURIComponent(String(value))
const safeFilename = (value: unknown) => String(value).replace(/[^A-Za-z0-9_.-]/g, '_').slice(0, 100) || 'claim'
const crossProjection = (report: any) => ({
  cohorts: Object.fromEntries(Object.entries(report.cohorts ?? {}).map(([name, value]) => {
    const { records: _records, ...aggregate } = value as Record<string, unknown>
    return [name, aggregate]
  })), execution_status: report.execution_status,
})
export async function warmMetricFiles() {
  const files = [path.join(ROOT, 'Approch-1/evaluation/model_results.json'), ...Object.values(DL_FILES).map(file => path.join(ROOT, 'Approch-2-DL/results', file))]
  const loaded = await Promise.allSettled([...files.map(file => metricsJson(file)),
    metricsJson(path.join(ROOT, 'Approch-1/evaluation/cross_paradigm_validation.json'), crossProjection)])
  return { loaded: loaded.filter(r => r.status === 'fulfilled').length, unavailable: loaded.filter(r => r.status === 'rejected').length }
}

async function jsonProxy(req: Request, res: Response, service: 'ml' | 'portal', route: string, method = 'GET', llm = false, moneyKind?: MoneyResponseKind) {
  let body = method === 'GET' ? undefined : moneyKind ? requestToUnits(req.body ?? {}) : req.body
  if (body && service === 'ml') body = stripModelMetadata(body)
  const upstream = await upstreamFetch(service, route, { method,
    headers: { 'content-type': 'application/json', cookie: req.headers.cookie ?? '' },
    ...(method === 'GET' ? {} : { body: JSON.stringify(body) }), signal: AbortSignal.timeout(llm ? 45_000 : 20_000),
  }, llm)
  let data = await upstream.json()
  if (upstream.ok && moneyKind) {
    data = responseToInr(data, moneyKind)
    res.setHeader('X-Amount-Currency', 'INR')
    if (method !== 'GET' && data && !Array.isArray(data) && typeof data === 'object') data.input_warnings = inputWarnings(req.body ?? {})
    if (moneyKind === 'batch' && Array.isArray(data?.adjudicated_claims)) {
      data.adjudicated_claims = data.adjudicated_claims.map((row: Record<string, unknown>) => ({ ...row, input_warnings: inputWarnings(row) }))
    }
  }
  res.status(upstream.status).json(data)
}
for (const family of ['ml', 'dl']) {
  router.post(`/${family}/predict`, requireAuth, inferenceLimit, (req, res) => jsonProxy(req, res, 'ml', `/predict/${family}?model=${encode(req.query.model ?? (family === 'ml' ? 'RandomForest' : 'MLP'))}`, 'POST', false, 'prediction'))
  router.post(`/${family}/compare`, requireAuth, inferenceLimit, (req, res) => jsonProxy(req, res, 'ml', `/predict/${family}/compare`, 'POST', false, 'prediction'))
}
router.get('/results/dl/all', async (_req, res) => {
  const rows = await Promise.all(Object.entries(DL_FILES).map(async ([name, file]) => {
    try { return [name, await metricsJson(path.join(ROOT, 'Approch-2-DL/results', file))] } catch { return null }
  }))
  res.json(Object.fromEntries(rows.filter((row): row is [string, any] => row !== null)))
})
router.get('/results/dl', async (req, res) => {
  const name = String(req.query.model ?? 'mlp').toLowerCase()
  const file = DL_FILES[name]
  if (!file) { res.status(404).json({ error: 'Unknown deep-learning model' }); return }
  try { res.json(await metricsJson(path.join(ROOT, 'Approch-2-DL/results', file))) }
  catch { res.status(404).json({ error: 'Deep-learning metrics unavailable' }) }
})
router.get('/results/ml', async (_req, res) => {
  try { res.json(await metricsJson(path.join(ROOT, 'Approch-1/evaluation/model_results.json'))) }
  catch { res.status(404).json({ error: 'Classical metrics unavailable' }) }
})
router.get('/results/cross-paradigm', async (_req, res) => {
  try {
    res.json(await metricsJson(path.join(ROOT, 'Approch-1/evaluation/cross_paradigm_validation.json'), crossProjection))
  } catch (error) {
    if ((error as NodeJS.ErrnoException).code === 'ENOENT') res.json({ cohorts: {}, execution_status: 'not run' })
    else res.status(503).json({ error: 'Benchmark evidence unavailable' })
  }
})
router.get('/decision/models', (req, res) => jsonProxy(req, res, 'portal', '/api/decision/models'))
router.post('/decision/models/refresh', requireAuth, inferenceLimit, (req, res) => jsonProxy(req, res, 'portal', '/api/decision/models/refresh', 'POST'))
router.post('/decision/custom', requireAuth, decisionLimit, (req, res) => jsonProxy(req, res, 'portal', '/api/decision/custom', 'POST', req.body?.decision_provider !== 'heuristic', 'decision'))
router.post('/agentic/investigate', requireAuth, inferenceLimit, (req, res) => jsonProxy(req, res, 'portal', '/api/agentic/investigate', 'POST', req.body?.agent_reasoning === 'gemini', 'investigation'))
const majorFields = ['ClaimAmount','PatientIncome','PatientAge','PatientGender','PatientMaritalStatus',
  'PatientEmploymentStatus','ProviderSpecialty','ClaimType','ClaimSubmissionMethod','ClaimDate']
export function majorClaim(input: Record<string, unknown>) {
  const units = requestToUnits(input)
  return Object.fromEntries(majorFields.filter(key => Object.hasOwn(units,key)).map(key => [key,units[key]]))
}
router.post('/agentic/evidence', requireAuth, inferenceLimit, async (req, res) => {
  const upstream = await upstreamFetch('agentic','/agentic/evidence/investigate',{
    method:'POST',headers:{'content-type':'application/json',cookie:req.headers.cookie ?? ''},
    body:JSON.stringify(majorClaim(req.body ?? {})),signal:AbortSignal.timeout(20_000),
  })
  const data = await upstream.json()
  // Preserve model-unit evidence bytes and their digest. INR belongs only to
  // presentation; converting values inside the proof would invalidate it.
  res.setHeader('Cache-Control','private, no-store')
  res.status(upstream.status).json(upstream.ok ? {...data,
    presentation:{amount_currency:'INR',inr_per_model_unit:inrPerModelUnit},
    input_warnings:inputWarnings(req.body ?? {})} : data)
})
router.get('/batch/sample-portfolio', (req, res) => jsonProxy(req, res, 'portal', '/api/batch/sample-portfolio', 'GET', false, 'portfolio'))
router.post('/batch/evaluate', requireAuth, batchLimit, (req, res) => jsonProxy(req, res, 'portal', '/api/batch/evaluate', 'POST', false, 'batch'))
router.get('/benchmark/all', (req, res) => jsonProxy(req, res, 'portal', '/api/benchmark/all', 'GET', false, 'catalog'))
router.get('/benchmark/bills/:claim_id', (req, res) => jsonProxy(req, res, 'portal', `/api/benchmark/bills/${encode(req.params.claim_id)}?format=json&currency=INR`, 'GET', false, 'bill'))
router.get('/benchmark/bills/:claim_id/verify', (req, res) => jsonProxy(req, res, 'portal', `/api/benchmark/bills/${encode(req.params.claim_id)}/verify`, 'GET', false, 'bill_verify'))
router.get('/benchmark/bills/:claim_id/pdf', async (req, res) => {
  const upstream = await upstreamFetch('portal', `/api/benchmark/bills/${encode(req.params.claim_id)}?format=pdf&currency=INR`, {
    headers: { cookie: req.headers.cookie ?? '' }, signal: AbortSignal.timeout(20_000),
  })
  if (!upstream.ok) { res.status(upstream.status).json({ error: 'Billing PDF unavailable' }); return }
  res.setHeader('Content-Type', 'application/pdf')
  res.setHeader('Content-Disposition', `attachment; filename="BILL-${safeFilename(req.params.claim_id)}.pdf"`)
  res.send(Buffer.from(await upstream.arrayBuffer()))
})
async function download(res: Response, files: string[], filename: string) {
  for (const file of files) {
    const target = path.join(ROOT, file)
    try { await access(target) } catch { continue }
    res.setHeader('Content-Disposition', `attachment; filename="${safeFilename(filename)}"`)
    res.sendFile(target); return
  }
  res.status(404).json({ error: 'Submission artifact unavailable' })
}
router.get('/paper/pdf', (_req, res) => download(res, ['submission/deliverables/IEEE_RESEARCH_PAPER.pdf', 'Approch-1/paper/IEEE_RESEARCH_PAPER.pdf'], 'IEEE_RESEARCH_PAPER.pdf'))
router.get('/report/pdf', (_req, res) => download(res, ['submission/deliverables/PROJECT_REPORT.pdf', 'submission/deliverables/TECHNICAL_REPORT.pdf'], 'Project_Report.pdf'))
router.get('/package/zip', (_req, res) => download(res, ['submission/deliverables/Submission_Package.zip'], 'Submission_Package.zip'))
for (const route of ['/presentation/pptx', '/deliverables/ppt']) {
  router.get(route, (_req, res) => download(res, ['submission/deliverables/Defense_Presentation.pptx', 'submission/deliverables/Presentation.pptx'], 'Defense_Presentation.pptx'))
}
export default router
