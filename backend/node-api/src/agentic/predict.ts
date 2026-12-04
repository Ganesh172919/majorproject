import { Router, type Request, type Response } from "express"
import { AgentResponse } from "../shared/schemas.js"
import { requireAuth } from "../routes/auth.js"
import { logger } from "../shared/logger.js"
import { upstreamFetch } from '../shared/upstream.js'
import { inferenceLimit } from '../shared/rateLimits.js'
import { BusyError } from '../shared/concurrency.js'
import { requestToUnits, responseToInr, inputWarnings, stripModelMetadata, MoneyInputError, formatModelMoney } from '../shared/currency.js'

const router = Router()

export function missingAgenticFields(raw: Record<string, any>): string[] {
  const fields = [['claim_amount','ClaimAmount'],['patient_age','PatientAge'],['patient_income','PatientIncome'],
    ['claim_type','ClaimType'],['provider_specialty','ProviderSpecialty'],['submission_method','ClaimSubmissionMethod']]
  return fields.filter(names=>names.every(name=>!Object.hasOwn(raw,name)||raw[name]===null||raw[name]===undefined||raw[name]==='')).map(names=>names[0])
}

interface NormalizedClaim {
  claim_amount: number
  patient_age: number
  patient_income: number
  claim_type: string
  provider_specialty: string
  submission_method: string
  cluster: number
  diagnosis_codes: string[]
  procedure_codes: string[]
}

function normalizeClaimPayload(raw: Record<string, any>): NormalizedClaim {
  return {
    claim_amount: Number(raw.claim_amount ?? raw.ClaimAmount ?? 0),
    patient_age: Number(raw.patient_age ?? raw.PatientAge ?? 45),
    patient_income: Number(raw.patient_income ?? raw.PatientIncome ?? 50000),
    claim_type: String(raw.claim_type ?? raw.ClaimType ?? "Routine"),
    provider_specialty: String(raw.provider_specialty ?? raw.ProviderSpecialty ?? "General Practice"),
    submission_method: String(raw.submission_method ?? raw.ClaimSubmissionMethod ?? "Online"),
    cluster: Number(raw.cluster ?? raw.Cluster ?? 1),
    diagnosis_codes: Array.isArray(raw.diagnosis_codes) ? raw.diagnosis_codes : [],
    procedure_codes: Array.isArray(raw.procedure_codes) ? raw.procedure_codes : [],
  }
}

export function evaluateClinicalRulesFallback(input: NormalizedClaim): AgentResponse {
  const findings: Array<{ rule: string; severity: string; detail: string; params?: Record<string, number> }> = []
  const income = Math.max(input.patient_income, 1)
  const amount = input.claim_amount
  const ratioPct = (amount / income) * 100

  let highHits = 0
  let medHits = 0

  if (ratioPct >= 20) {
    highHits += 1
    findings.push({
      rule: "INCOME_RATIO_EXTREME",
      severity: "HIGH",
      detail: `Claim equals ${ratioPct.toFixed(1)}% of annual income (>=20%).`,
    })
  } else if (ratioPct >= 12.5) {
    medHits += 1
    findings.push({
      rule: "INCOME_RATIO_ELEVATED",
      severity: "MEDIUM",
      detail: `Claim equals ${ratioPct.toFixed(1)}% of annual income (12.5%-20%).`,
    })
  }

  if (input.provider_specialty === "Pediatrics" && input.patient_age >= 19) {
    highHits += 1
    findings.push({
      rule: "SPECIALTY_AGE_MISMATCH",
      severity: "HIGH",
      detail: `Pediatrics specialty billed for adult patient (age ${input.patient_age}).`,
    })
  }

  if (input.claim_type === "Routine" && amount >= 6500) {
    highHits += 1
    findings.push({
      rule: "ROUTINE_BILLING_SPIKE",
      severity: "HIGH",
      params: { amount_units: amount, threshold_units: 6500 },
      detail: `Routine claim amount ${formatModelMoney(amount)} meets or exceeds the ${formatModelMoney(6500)} study threshold.`,
    })
  }

  if (input.claim_type === "Emergency" && amount < 200) {
    medHits += 1
    findings.push({
      rule: "EMERGENCY_UNDER_BILLING",
      severity: "MEDIUM",
      params: { amount_units: amount, threshold_units: 200 },
      detail: `Emergency claim amount ${formatModelMoney(amount)} is below the ${formatModelMoney(200)} study threshold.`,
    })
  }

  if (income <= 53000 && amount >= 6000) {
    highHits += 1
    findings.push({
      rule: "HIGH_VALUE_LOW_INCOME",
      severity: "HIGH",
      params: { amount_units: amount, income_units: input.patient_income, threshold_units: 6000, income_threshold_units: 53000 },
      detail: `Claim at least ${formatModelMoney(6000)} with annual income at most ${formatModelMoney(53000)} triggers a study screening rule.`,
    })
  }

  if (input.submission_method === "Paper" && amount >= 8000) {
    medHits += 1
    findings.push({
      rule: "MANUAL_PAPER_HIGH_VALUE",
      severity: "MEDIUM",
      params: { amount_units: amount, threshold_units: 8000 },
      detail: `Paper submission at least ${formatModelMoney(8000)} requires source-document review under the study rule.`,
    })
  }

  const fraudScore = Number(Math.min(0.05 + highHits * 0.28 + medHits * 0.14, 0.96).toFixed(4))
  const prediction = fraudScore >= 0.5 ? "Fraud" : "Legitimate"
  const nowIso = new Date().toISOString()

  const auditTrail = [
    { agent: "ingestion", status: "completed", timestamp: nowIso, details: { submission_method: input.submission_method } },
    { agent: "validation", status: "completed", timestamp: nowIso, details: { claim_type: input.claim_type, patient_age: input.patient_age } },
    { agent: "risk-scorer", status: "completed", score: fraudScore, timestamp: nowIso, details: { rules_triggered: findings } },
    {
      agent: "xai-explainer",
      status: "completed",
      timestamp: nowIso,
      features: {
        claim_to_income_ratio: Number((amount / income).toFixed(4)),
        claim_amount: amount,
        patient_age: input.patient_age,
      },
    },
    { agent: "decision-policy", status: "completed", timestamp: nowIso, details: { verdict: prediction, high_hits: highHits, med_hits: medHits } },
    { agent: "audit", status: "completed", timestamp: nowIso, details: { fallback_mode: "clinical-rules-parity" } },
  ]

  return {
    prediction,
    fraud_score: fraudScore,
    model_name: "Approach-3-ClinicalRules-Fallback",
    feature_count: 6,
    agent_id: "agent-node-parity",
    audit_trail: auditTrail,
  }
}

router.post("/predict", requireAuth, inferenceLimit, async (req: Request, res: Response, next) => {
  const startedAt = performance.now()
  const requestId = res.getHeader("x-request-id")?.toString() ?? "unknown"
  try {
    const missing = missingAgenticFields(req.body ?? {})
    if (missing.length) {
      res.status(422).json({error:'Complete source-supported claim inputs are required; no demo defaults are applied.',
        detail:missing.map(field=>({type:'missing',loc:['body',field],msg:'Field required'}))})
      return
    }
    const normalized = normalizeClaimPayload(stripModelMetadata(requestToUnits(req.body ?? {})))
    const warnings = inputWarnings(req.body ?? {})
    logger.info("agentic.predict.started", {
      request_id: requestId,
    })
    if (!Number.isFinite(normalized.claim_amount) || normalized.claim_amount < 0) {
      res.status(400).json({ error: "claim_amount must be a valid non-negative number." })
      return
    }
    if (!Number.isInteger(normalized.patient_age) || normalized.patient_age < 0 || normalized.patient_age > 120) {
      res.status(422).json({ error: "patient_age must be a whole number between 0 and 120." })
      return
    }
    if (!Number.isFinite(normalized.patient_income) || normalized.patient_income < 0) {
      res.status(422).json({ error: "patient_income must be a valid non-negative number." })
      return
    }

    try {
      const upstream = await upstreamFetch('agentic', '/agentic/predict', {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(normalized),
        signal: AbortSignal.timeout(5000),
      })
      if (upstream.ok) {
        const data = await upstream.json()
        logger.info("agentic.predict.upstream_success", {
          request_id: requestId,
          status: upstream.status,
          duration_ms: Math.round(performance.now() - startedAt),
        })
        res.json({ ...responseToInr(data, 'chain'), served_by: "approach3-service-8020", input_warnings: warnings })
        return
      }
      // A 4xx is a real validation answer; never hide it behind the fallback.
      if (upstream.status >= 400 && upstream.status < 500) {
        logger.warn("agentic.predict.upstream_rejected", {
          request_id: requestId,
          status: upstream.status,
          duration_ms: Math.round(performance.now() - startedAt),
        })
        res.status(upstream.status).json({ error: "Claim rejected by the agentic service", detail: await upstream.json() })
        return
      }
      logger.warn("agentic.predict.upstream_failed", {
        request_id: requestId,
        status: upstream.status,
        duration_ms: Math.round(performance.now() - startedAt),
      })
    } catch (error) {
      if (error instanceof BusyError) throw error
      logger.warn("agentic.predict.upstream_unavailable", {
        request_id: requestId,
        reason: error instanceof Error ? error.name : "unknown",
        duration_ms: Math.round(performance.now() - startedAt),
      })
    }

    logger.info("agentic.predict.fallback_success", {
      request_id: requestId,
      duration_ms: Math.round(performance.now() - startedAt),
    })
    res.json({ ...responseToInr(evaluateClinicalRulesFallback(normalized), 'chain'), served_by: "node-fallback-rules", input_warnings: warnings })
  } catch (error) {
    if (error instanceof BusyError || error instanceof MoneyInputError) { next(error); return }
    logger.error("agentic.predict.failed", {
      request_id: requestId,
      reason: error instanceof Error ? error.name : "unknown",
      duration_ms: Math.round(performance.now() - startedAt),
    })
    res.status(500).json({ error: "Internal server error" })
  }
})

export default router
