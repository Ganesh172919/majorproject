/**
 * ML / DL proxy routes.
 *
 * POST /api/dl/predict   → FastAPI ml-service at ML_SERVICE_URL (default http://127.0.0.1:8000)
 * GET  /api/results/dl   → DL metrics JSON (mlp_metrics.json)
 * GET  /api/results/ml   → Classical ML metrics JSON (model_results.json)
 */

import { Router, Request, Response } from "express"
import path from "path"
import { readFileSync, existsSync } from "fs"
import { fileURLToPath } from "url"
import { requireAuth } from "./auth.js"

const router = Router()

const ML_SERVICE_URL = process.env.ML_SERVICE_URL ?? "http://127.0.0.1:8000"

// ─── DL prediction proxy (signed-in users only) ─────────────────────────────
router.post("/dl/predict", requireAuth, async (req: Request, res: Response) => {
  const model = (req.query.model as string) || "MLP"
  try {
    const upstream = await fetch(`${ML_SERVICE_URL}/predict/dl?model=${encodeURIComponent(model)}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(req.body),
      signal: AbortSignal.timeout(20_000),
    })
    const data = await upstream.json()
    if (!upstream.ok) {
      res.status(upstream.status).json(data)
      return
    }
    res.json(data)
  } catch (err: any) {
    console.error("DL proxy error:", err?.message)
    res.status(502).json({ error: "Deep learning service unavailable", detail: String(err?.message ?? err) })
  }
})

// ─── Classical ML prediction proxy (signed-in users only) ───────────────────
router.post("/ml/predict", requireAuth, async (req: Request, res: Response) => {
  const model = (req.query.model as string) || "RandomForest"
  try {
    const upstream = await fetch(`${ML_SERVICE_URL}/predict/ml?model=${encodeURIComponent(model)}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(req.body),
      signal: AbortSignal.timeout(20_000),
    })
    const data = await upstream.json()
    if (!upstream.ok) {
      res.status(upstream.status).json(data)
      return
    }
    res.json(data)
  } catch (err: any) {
    console.error("Classical ML proxy error:", err?.message)
    res.status(502).json({ error: "ML service unavailable", detail: String(err?.message ?? err) })
  }
})

// ─── Static result files ────────────────────────────────────────────────────
const __dirname = path.dirname(fileURLToPath(import.meta.url))
const PROJECT_ROOT = path.resolve(__dirname, "../../../../")

const DL_METRIC_FILES: Record<string, string> = {
  mlp: "mlp_metrics.json",
  residualmlp: "residualmlp_metrics.json",
  cnn1d: "cnn1d_metrics.json",
  tabtransformer: "tabtransformer_metrics.json",
  autoencoder: "autoencoder_metrics.json",
}

router.get("/results/dl/all", (_req: Request, res: Response) => {
  try {
    const results: Record<string, any> = {}
    for (const [key, filename] of Object.entries(DL_METRIC_FILES)) {
      const p = path.join(PROJECT_ROOT, "Approch-2-DL", "results", filename)
      try {
        results[key] = JSON.parse(readFileSync(p, "utf-8"))
      } catch {
        // checkpoint/metrics not found for this model
      }
    }
    res.json(results)
  } catch {
    res.status(500).json({ error: "Failed to read DL metrics" })
  }
})

router.get("/results/dl", (req: Request, res: Response) => {
  const model = (req.query.model as string)?.toLowerCase() || "mlp"
  const filename = DL_METRIC_FILES[model] || "mlp_metrics.json"
  try {
    const p = path.join(PROJECT_ROOT, "Approch-2-DL", "results", filename)
    const data = JSON.parse(readFileSync(p, "utf-8"))
    res.json(data)
  } catch {
    res.status(404).json({ error: `DL metrics file not found for ${model}` })
  }
})

router.get("/results/ml", (_req: Request, res: Response) => {
  try {
    const p = path.join(PROJECT_ROOT, "Approch-1", "evaluation", "model_results.json")
    const data = JSON.parse(readFileSync(p, "utf-8"))
    res.json(data)
  } catch {
    res.status(404).json({ error: "ML results file not found" })
  }
})

router.get("/results/cross-paradigm", (_req: Request, res: Response) => {
  try {
    const reportPath = path.join(PROJECT_ROOT, "Approch-1", "evaluation", "cross_paradigm_validation.json")
    const report = JSON.parse(readFileSync(reportPath, "utf-8"))
    // Keep record-level evidence in the research portal download. This route
    // serves the same measured cohort summaries without megabytes of raw rows.
    const cohorts = Object.fromEntries(Object.entries(report.cohorts ?? {}).map(([key, value]) => {
      const { records: _records, ...summary } = value as Record<string, unknown>
      return [key, summary]
    }))
    res.json({ cohorts, execution_status: report.execution_status })
  } catch (error) {
    if ((error as NodeJS.ErrnoException).code === 'ENOENT') {
      res.json({ cohorts: {}, execution_status: 'not run' })
      return
    }
    res.status(503).json({ error: "Benchmark evidence unavailable" })
  }
})

router.get("/decision/models", async (_req: Request, res: Response) => {
  try {
    const unifiedUrl = process.env.UNIFIED_WEBAPP_URL ?? "http://127.0.0.1:8001"
    const upstream = await fetch(`${unifiedUrl}/api/decision/models`, {
      signal: AbortSignal.timeout(10_000),
    })
    const data = await upstream.json()
    res.json(data)
  } catch (err: any) {
    res.status(502).json({ error: "Decision model catalog unavailable", detail: String(err?.message ?? err) })
  }
})

router.post("/decision/custom", requireAuth, async (req: Request, res: Response) => {
  try {
    const unifiedUrl = process.env.UNIFIED_WEBAPP_URL ?? "http://127.0.0.1:8001"
    const upstream = await fetch(`${unifiedUrl}/api/decision/custom`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        cookie: req.headers.cookie ?? "",
      },
      body: JSON.stringify(req.body),
      signal: AbortSignal.timeout(45_000),
    })
    const data = await upstream.json()
    res.status(upstream.status).json(data)
  } catch (err: any) {
    res.status(502).json({ error: "Decision custom evaluation unavailable", detail: String(err?.message ?? err) })
  }
})

// ─── Agent K 7-Tool Deep-Dive Autonomous Investigation ───────────────────────
router.post("/agentic/investigate", requireAuth, async (req: Request, res: Response) => {
  try {
    const unifiedUrl = process.env.UNIFIED_WEBAPP_URL ?? "http://127.0.0.1:8001"
    const upstream = await fetch(`${unifiedUrl}/api/agentic/investigate`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        cookie: req.headers.cookie ?? "",
      },
      body: JSON.stringify(req.body),
      signal: AbortSignal.timeout(30_000),
    })
    const data = await upstream.json()
    res.status(upstream.status).json(data)
  } catch (err: any) {
    res.status(502).json({ error: "Agent K investigation service unavailable", detail: String(err?.message ?? err) })
  }
})

// ─── Batch Portfolio & Evaluation Proxies ───────────────────────────────────
router.get("/batch/sample-portfolio", async (_req: Request, res: Response) => {
  try {
    const unifiedUrl = process.env.UNIFIED_WEBAPP_URL ?? "http://127.0.0.1:8001"
    const upstream = await fetch(`${unifiedUrl}/api/batch/sample-portfolio`, {
      signal: AbortSignal.timeout(10_000),
    })
    const data = await upstream.json()
    res.json(data)
  } catch (err: any) {
    res.status(502).json({ error: "Batch portfolio unavailable", detail: String(err?.message ?? err) })
  }
})

router.post("/batch/evaluate", requireAuth, async (req: Request, res: Response) => {
  try {
    const unifiedUrl = process.env.UNIFIED_WEBAPP_URL ?? "http://127.0.0.1:8001"
    const upstream = await fetch(`${unifiedUrl}/api/batch/evaluate`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        cookie: req.headers.cookie ?? "",
      },
      body: JSON.stringify(req.body),
      signal: AbortSignal.timeout(45_000),
    })
    const data = await upstream.json()
    res.status(upstream.status).json(data)
  } catch (err: any) {
    res.status(502).json({ error: "Batch evaluation failed", detail: String(err?.message ?? err) })
  }
})

// ─── Hospital Billing Documents & Verification ─────────────────────────────
router.get("/benchmark/bills/:claim_id", async (req: Request, res: Response) => {
  try {
    const unifiedUrl = process.env.UNIFIED_WEBAPP_URL ?? "http://127.0.0.1:8001"
    const claimId = String(req.params.claim_id)
    const upstream = await fetch(`${unifiedUrl}/api/benchmark/bills/${encodeURIComponent(claimId)}?format=json`, {
      headers: { Accept: "application/json" },
      signal: AbortSignal.timeout(10_000),
    })
    const contentType = upstream.headers.get("content-type") || ""
    if (contentType.includes("application/json")) {
      const data = await upstream.json()
      return res.status(upstream.status).json(data)
    }
    const buf = await upstream.arrayBuffer()
    res.setHeader("Content-Type", contentType || "application/pdf")
    res.status(upstream.status).send(Buffer.from(buf))
  } catch (err: any) {
    res.status(502).json({ error: "Billing document unavailable", detail: String(err?.message ?? err) })
  }
})

router.get("/benchmark/bills/:claim_id/pdf", async (req: Request, res: Response) => {
  try {
    const unifiedUrl = process.env.UNIFIED_WEBAPP_URL ?? "http://127.0.0.1:8001"
    const claimId = String(req.params.claim_id)
    const upstream = await fetch(`${unifiedUrl}/api/benchmark/bills/${encodeURIComponent(claimId)}?format=pdf`, {
      signal: AbortSignal.timeout(10_000),
    })
    if (!upstream.ok) {
      return res.status(upstream.status).json({ error: "Failed to download PDF bill" })
    }
    const buf = await upstream.arrayBuffer()
    res.setHeader("Content-Type", "application/pdf")
    res.setHeader("Content-Disposition", `attachment; filename="BILL-${claimId}.pdf"`)
    res.status(upstream.status).send(Buffer.from(buf))
  } catch (err: any) {
    res.status(502).json({ error: "Billing PDF download failed", detail: String(err?.message ?? err) })
  }
})

router.get("/benchmark/bills/:claim_id/verify", async (req: Request, res: Response) => {
  try {
    const unifiedUrl = process.env.UNIFIED_WEBAPP_URL ?? "http://127.0.0.1:8001"
    const claimId = String(req.params.claim_id)
    const upstream = await fetch(`${unifiedUrl}/api/benchmark/bills/${encodeURIComponent(claimId)}/verify`, {
      signal: AbortSignal.timeout(10_000),
    })
    const data = await upstream.json()
    res.status(upstream.status).json(data)
  } catch (err: any) {
    res.status(502).json({ error: "Billing verification failed", detail: String(err?.message ?? err) })
  }
})

// ─── Research Benchmark Matrices & Deliverables ─────────────────────────────
router.get("/benchmark/all", async (_req: Request, res: Response) => {
  try {
    const unifiedUrl = process.env.UNIFIED_WEBAPP_URL ?? "http://127.0.0.1:8001"
    const upstream = await fetch(`${unifiedUrl}/api/benchmark/all`, {
      signal: AbortSignal.timeout(10_000),
    })
    const data = await upstream.json()
    res.json(data)
  } catch (err: any) {
    res.status(502).json({ error: "Benchmark suite unavailable", detail: String(err?.message ?? err) })
  }
})

router.get("/paper/pdf", (_req: Request, res: Response) => {
  const primaryPath = path.join(PROJECT_ROOT, "submission", "deliverables", "IEEE_RESEARCH_PAPER.pdf")
  const fallbackPath = path.join(PROJECT_ROOT, "Approch-1", "paper", "IEEE_RESEARCH_PAPER.pdf")
  const target = existsSync(primaryPath) ? primaryPath : existsSync(fallbackPath) ? fallbackPath : null
  if (target) {
    res.setHeader("Content-Disposition", 'attachment; filename="IEEE_Transactions_Healthcare_Fraud_Detection.pdf"')
    res.setHeader("Content-Type", "application/pdf")
    res.sendFile(target)
  } else {
    res.status(404).json({ error: "IEEE research paper PDF not found." })
  }
})

router.get("/report/pdf", (_req: Request, res: Response) => {
  const primaryPath = path.join(PROJECT_ROOT, "submission", "deliverables", "PROJECT_REPORT.pdf")
  const fallbackPath = path.join(PROJECT_ROOT, "submission", "deliverables", "TECHNICAL_REPORT.pdf")
  const target = existsSync(primaryPath) ? primaryPath : existsSync(fallbackPath) ? fallbackPath : null
  if (target) {
    res.setHeader("Content-Disposition", 'attachment; filename="IIIT_Dharwad_Project_Report.pdf"')
    res.setHeader("Content-Type", "application/pdf")
    res.sendFile(target)
  } else {
    res.status(404).json({ error: "Project report PDF not found." })
  }
})

router.get("/package/zip", (_req: Request, res: Response) => {
  const zipPath = path.join(PROJECT_ROOT, "submission", "deliverables", "Submission_Package.zip")
  if (existsSync(zipPath)) {
    res.setHeader("Content-Disposition", 'attachment; filename="Submission_Package.zip"')
    res.setHeader("Content-Type", "application/zip")
    res.sendFile(zipPath)
  } else {
    res.status(404).json({ error: "Submission Package ZIP not found." })
  }
})

router.get("/presentation/pptx", (_req: Request, res: Response) => {
  const pptPath = path.join(PROJECT_ROOT, "submission", "deliverables", "Presentation.pptx")
  if (existsSync(pptPath)) {
    res.setHeader("Content-Disposition", 'attachment; filename="Healthcare_Fraud_Defense_Presentation.pptx"')
    res.setHeader("Content-Type", "application/vnd.openxmlformats-officedocument.presentationml.presentation")
    res.sendFile(pptPath)
  } else {
    res.status(404).json({ error: "Defense presentation PPTX not found." })
  }
})

router.get("/deliverables/ppt", (_req: Request, res: Response) => {
  const pptPath = path.join(PROJECT_ROOT, "submission", "deliverables", "Presentation.pptx")
  if (existsSync(pptPath)) {
    res.setHeader("Content-Disposition", 'attachment; filename="Healthcare_Fraud_Defense_Presentation.pptx"')
    res.setHeader("Content-Type", "application/vnd.openxmlformats-officedocument.presentationml.presentation")
    res.sendFile(pptPath)
  } else {
    res.status(404).json({ error: "Defense presentation PPTX not found." })
  }
})

export default router
