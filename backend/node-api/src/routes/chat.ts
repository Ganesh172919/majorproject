import { Router, type Request, type Response } from "express"
import path from "path"
import { fileURLToPath } from "url"
import { recordNodeChatExchange, requireAuth } from "./auth.js"
import { metricsJson } from '../shared/metricsFiles.js'
import { upstreamFetch } from '../shared/upstream.js'
import { decisionLimit } from '../shared/rateLimits.js'
import { BusyError } from '../shared/concurrency.js'
import { logger } from '../shared/logger.js'
import { requestToUnits, responseToInr, MoneyInputError } from '../shared/currency.js'

const router = Router()
router.use((_req,res,next)=>{res.setHeader('Cache-Control','private, no-store');next()})

const PROJECT_ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../../../../")

async function readJson(...parts: string[]): Promise<any> {
  try {
    return await metricsJson(path.join(PROJECT_ROOT, ...parts))
  } catch {
    return null
  }
}

/** Offline answers quote the saved metric files, so they cannot drift from the artifacts. */
async function measuredSummaries(): Promise<{ ml: string; dl: string }> {
  const ml = (await readJson("Approch-1", "evaluation", "model_results.json") ?? []) as Array<Record<string, number | string>>
  const mlText = ml.length
    ? [...ml].sort((a, b) => Number(b.Test_PR_AUC) - Number(a.Test_PR_AUC))
        .map((r) => `${r.Model} F1=${Number(r.Test_F1).toFixed(4)}, PR-AUC=${Number(r.Test_PR_AUC).toFixed(4)}`).join("; ")
    : "metric file Approch-1/evaluation/model_results.json not found"
  const dlRows = (await Promise.all(["mlp", "residualmlp", "cnn1d", "tabtransformer", "autoencoder"]
    .map(async name => ({ name, data: await readJson("Approch-2-DL", "results", `${name}_metrics.json`) }))))
    .filter(row => row.data?.metrics?.test)
  const dlText = dlRows.length
    ? dlRows.map(({ name, data }) => `${data.model ?? name} F1=${Number(data.metrics.test.f1).toFixed(4)}, PR-AUC=${Number(data.metrics.test.pr_auc).toFixed(4)}`).join("; ")
    : "Approach 2 metric files not found"
  return { ml: mlText, dl: dlText }
}

async function buildOfflineConsensus(message: string, target: string) {
  const wantAll = target === "all" || target === "everything"
  const responses: Record<string, { title: string; answer: string }> = {}
  const measured = await measuredSummaries()
  if (wantAll || target === "approach1") {
    responses.approach1 = {
      title: "Approach 1: Classical ML (held-out 675-claim test split)",
      answer: `Saved test metrics: ${measured.ml}.`,
    }
  }
  if (wantAll || target === "approach2") {
    responses.approach2 = {
      title: "Approach 2: PyTorch Deep Learning (same test split)",
      answer: `Saved test metrics: ${measured.dl}. The Autoencoder score is reconstruction error, not a fraud probability.`,
    }
  }
  if (wantAll || target === "approach3") {
    responses.approach3 = {
      title: "Approach 3: Autonomous Multi-Agent Pipeline",
      answer:
        "The standard pipeline evaluates six bounded study-rule stages. The separate Agent K workflow also retrieves training-only neighbors and records a tool trace. These outputs support human review and do not certify fraud or compliance.",
    }
  }
  if (wantAll || target === "approach4") {
    responses.approach4 = {
      title: "Approach 4: Structured Decision Support",
      answer: `Offline guide for "${message.slice(0, 80)}": the research portal on port 8001 is not reachable, so no claim was scored. Start it to run the models; every verdict there is a recommendation for a human reviewer.`,
    }
  }
  return responses
}

function formatResponsesMarkdown(responses: Record<string, { title?: string; answer?: string }>): string {
  return Object.values(responses)
    .map((entry) => `**${entry.title ?? "Model"}**\n${entry.answer ?? ""}`)
    .join("\n\n")
}

router.post("/", requireAuth, decisionLimit, async (req: Request, res: Response, next) => {
  try {
    const { message, target = "all", claim_data = null, claim_id = null, decision_options = null } = req.body ?? {}
    if (!message || !String(message).trim()) {
      res.status(400).json({ error: "Message is required" })
      return
    }
    const cleanMsg = String(message).trim()
    const cleanTarget = String(target || "all").toLowerCase()

    // 1. Primary path: Proxy to Unified FastAPI Hub (:8001/api/chat) for live Approaches 1-4 + SQLite history
    if (res.locals.authSource !== 'node-fallback') try {
      const upstream = await upstreamFetch('portal', '/api/chat', {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          cookie: req.headers.cookie ?? "",
        },
        body: JSON.stringify({
          message: cleanMsg,
          target: cleanTarget,
          claim_id,
          decision_options,
          claim_data: claim_data ? requestToUnits(claim_data) : null,
        }),
        // Claim analysis runs 11 models and may call a cloud LLM.
        signal: AbortSignal.timeout(45000),
      }, true)
      // 401/403/404/422 from the portal are real answers (sign in, wrong owner,
      // invalid claim) and must reach the user instead of a canned fallback.
      if (upstream.status >= 400 && upstream.status < 500) {
        res.status(upstream.status).json(await upstream.json())
        return
      }
      if (upstream.ok) {
        const data = (await upstream.json()) as {
          responses?: Record<string, { title?: string; answer?: string }>
          saved_for_user?: string | null
          claim_analyzed?: boolean
          chat_id?: number
          explanation_claim?: Record<string, unknown> | null
          claim_context_source?: string
        }
        const response = responseToInr({
          responses: data.responses ?? {},
          saved_for_user: data.saved_for_user ?? null,
          claim_analyzed: Boolean(data.claim_analyzed),
          explanation_claim: data.explanation_claim ?? null,
          claim_context_source: data.claim_context_source ?? 'none',
          source: "unified-hub-8001",
        }, 'chat')
        res.setHeader('Cache-Control','private, no-store')
        res.json({ ...response, reply: formatResponsesMarkdown(response.responses) || 'All 4 paradigms responded.' })
        return
      }
    } catch (error) {
      if (error instanceof BusyError || error instanceof MoneyInputError) throw error
      // The portal is the only service that evaluates claims and calls Decision models.
    }

    const fallbackResponses = await buildOfflineConsensus(cleanMsg, cleanTarget)
    if (res.locals.authSource === 'node-fallback') await recordNodeChatExchange(res.locals.user.username, cleanTarget, cleanMsg, fallbackResponses)
    res.json(responseToInr({
      reply: formatResponsesMarkdown(fallbackResponses),
      responses: fallbackResponses,
      source: "empirical-consensus-fallback",
    }, 'chat'))
  } catch (error: any) {
    if (error instanceof BusyError || error instanceof MoneyInputError) { next(error); return }
    logger.error('chat.request.failed', { error_type: error?.name ?? 'Error' })
    res.status(500).json({ error: "Failed to generate response" })
  }
})

export default router
