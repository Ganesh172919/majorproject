import { Router, type Request, type Response } from "express"
import { readFileSync } from "fs"
import path from "path"
import { fileURLToPath } from "url"
import { recordNodeChatExchange } from "./auth.js"

const router = Router()

const UNIFIED_URL = process.env.UNIFIED_WEBAPP_URL ?? "http://127.0.0.1:8001"
const PROJECT_ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../../../../")

function readJson(...parts: string[]): any {
  try {
    return JSON.parse(readFileSync(path.join(PROJECT_ROOT, ...parts), "utf-8"))
  } catch {
    return null
  }
}

/** Offline answers quote the saved metric files, so they cannot drift from the artifacts. */
function measuredSummaries(): { ml: string; dl: string } {
  const ml = (readJson("Approch-1", "evaluation", "model_results.json") ?? []) as Array<Record<string, number | string>>
  const mlText = ml.length
    ? [...ml].sort((a, b) => Number(b.Test_PR_AUC) - Number(a.Test_PR_AUC))
        .map((r) => `${r.Model} F1=${Number(r.Test_F1).toFixed(4)}, PR-AUC=${Number(r.Test_PR_AUC).toFixed(4)}`).join("; ")
    : "metric file Approch-1/evaluation/model_results.json not found"
  const dlRows = ["mlp", "residualmlp", "cnn1d", "tabtransformer", "autoencoder"]
    .map((name) => ({ name, data: readJson("Approch-2-DL", "results", `${name}_metrics.json`) }))
    .filter((row) => row.data?.metrics?.test)
  const dlText = dlRows.length
    ? dlRows.map(({ name, data }) => `${data.model ?? name} F1=${Number(data.metrics.test.f1).toFixed(4)}, PR-AUC=${Number(data.metrics.test.pr_auc).toFixed(4)}`).join("; ")
    : "Approach 2 metric files not found"
  return { ml: mlText, dl: dlText }
}

function buildOfflineConsensus(message: string, target: string) {
  const wantAll = target === "all" || target === "everything"
  const responses: Record<string, { title: string; answer: string }> = {}
  const measured = measuredSummaries()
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
        "Executes deterministic clinical and economic policy rules (Claim-to-Income Ratio >=20%, Pediatrics-Age Mismatch, Routine Billing Spike >=$6,500) plus KNN evidence retrieval and immutable chain-of-custody XAI audit trails.",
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

router.post("/", async (req: Request, res: Response) => {
  try {
    const { message, target = "all", claim_data = null, claim_id = null } = req.body ?? {}
    if (!message || !String(message).trim()) {
      res.status(400).json({ error: "Message is required" })
      return
    }
    const cleanMsg = String(message).trim()
    const cleanTarget = String(target || "all").toLowerCase()

    // 1. Primary path: Proxy to Unified FastAPI Hub (:8001/api/chat) for live Approaches 1-4 + SQLite history
    try {
      const upstream = await fetch(`${UNIFIED_URL}/api/chat`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          cookie: req.headers.cookie ?? "",
        },
        body: JSON.stringify({
          message: cleanMsg,
          target: cleanTarget,
          claim_id,
          claim_data,
        }),
        // Claim analysis runs 11 models and may call a cloud LLM.
        signal: AbortSignal.timeout(60000),
      })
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
        }
        const formattedReply = formatResponsesMarkdown(data.responses ?? {})
        if (data.saved_for_user && data.responses) {
          recordNodeChatExchange(data.saved_for_user, cleanTarget, cleanMsg, data.responses)
        }
        res.json({
          reply: formattedReply || "All 4 paradigms responded.",
          responses: data.responses ?? {},
          saved_for_user: data.saved_for_user ?? null,
          claim_analyzed: Boolean(data.claim_analyzed),
          source: "unified-hub-8001",
        })
        return
      }
    } catch {
      // The portal is the only service that evaluates claims and calls Decision models.
    }

    const fallbackResponses = buildOfflineConsensus(cleanMsg, cleanTarget)
    res.json({
      reply: formatResponsesMarkdown(fallbackResponses),
      responses: fallbackResponses,
      source: "empirical-consensus-fallback",
    })
  } catch (error: any) {
    console.error("Chat error:", error?.message ?? error)
    res.status(500).json({ error: "Failed to generate response" })
  }
})

export default router
