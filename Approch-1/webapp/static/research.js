/* Student demonstration diagnostics. Only route/status/timing metadata is logged. */
(() => {
  'use strict';
  const events = [];
  let latestRun = null;
  let validation = null;
  const originalFetch = window.fetch.bind(window);
  const escape = value => String(value ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  const number = value => typeof value === 'number' && Number.isFinite(value) ? value.toFixed(3) : 'N/A';
  function log(item) {
    events.push({time: new Date().toISOString(), ...item});
    if (events.length > 100) events.shift();
    const box = document.getElementById('requestLogBox');
    if (box) {
      box.textContent = events.map(e => `${new Date(e.time).toLocaleTimeString('en-IN',{timeZone:'Asia/Kolkata',hour12:false})} IST  ${e.status}  ${e.method || ''} ${e.path || ''}  ${e.ms == null ? '' : e.ms + ' ms'}${e.message ? '  ' + e.message : ''}`).join('\n');
      box.scrollTop = box.scrollHeight;
    }
  }
  window.researchLog = log;
  // Routes whose JSON carries server-side stage telemetry worth drawing as boxes.
  const RUN_ROUTES = {
    '/api/evaluate': 'Full evaluation (all four approaches)',
    '/api/agentic/investigate': 'Agent K investigation',
    '/api/decision/custom': 'Custom decision-model call',
    '/api/batch/evaluate': 'Batch triage',
    '/api/batch/upload-evaluate': 'Batch triage (uploaded file)',
    '/api/chat': 'Talk to all models',
    '/api/intel/assess': 'Claim Intelligence assessment',
    '/api/documents/analyze': 'Document forensics',
  };
  const runs = [];
  window.fetch = async (input, init = {}) => {
    const url = new URL(typeof input === 'string' ? input : input.url, location.href);
    const path = url.pathname;
    const start = performance.now();
    const method = init.method || 'GET';
    const controller = new AbortController();
    // Live LLM calls through free models can take 30 s or more; allow 95 s.
    const timer = setTimeout(() => controller.abort(), 95000);
    try {
      const response = await originalFetch(input, {...init, signal: init.signal || controller.signal});
      const ms = +(performance.now() - start).toFixed(1);
      log({method, path, status: response.status, ms});
      if (RUN_ROUTES[path] && response.ok) {
        response.clone().json().then(data => renderRun(path, data, ms)).catch(() => {});
      }
      return response;
    } catch (error) {
      log({method, path, status: 'ERROR', ms: +(performance.now() - start).toFixed(1), message: error.name === 'AbortError' ? 'Request deadline exceeded; retry or select local rules' : 'Server unavailable'});
      throw error;
    } finally { clearTimeout(timer); }
  };
  function stagesFor(path, data) {
    if (data.telemetry?.stages) {
      const {telemetry} = data;
      if (telemetry.run_type === 'full_evaluation') {
        const tools = (telemetry.agent_tools || data.agentic_evaluation?.agent_tools || []).map(tool => ({
          stage: `Agent K · ${tool.tool}`,
          status: tool.status === 'SUCCESS' ? 'PASS' : tool.status,
          latency_ms: tool.latency_ms,
          detail: tool.started_at ? `Started at ${tool.started_at}` : '',
        }));
        const attempts = (telemetry.provider_attempts || []).map((attempt, index) => ({
          stage: `${attempt.provider} attempt ${index + 1}`,
          status: {valid: 'PASS', skipped: 'SKIPPED'}[attempt.status] || 'FAILED',
          latency_ms: attempt.latency_ms,
          detail: [attempt.actual_model || attempt.requested_model,
            attempt.http_status ? `HTTP ${attempt.http_status}` : null, attempt.failure_reason,
            attempt.retry_after_seconds ? `Retry after ${attempt.retry_after_seconds} s` : null].filter(Boolean).join(' · '),
        }));
        return telemetry.stages.flatMap(stage => {
          if (stage.stage === 'Approach 3 · Agent K') return [stage, ...tools];
          if (stage.stage === 'Decision support') return [...attempts, stage];
          return [stage];
        });
      }
      return telemetry.stages;
    }
    if (path === '/api/chat') {
      // Chat answers are assembled per approach; show one box per answer card.
      return Object.entries(data.responses || {}).map(([key, value]) => ({
        stage: value.title || key,
        // "live_*" = models actually ran for this message; otherwise a local guide/rule answered.
        status: (value.evidence_source || '').startsWith('live') ? 'PASS' : 'LOCAL',
        latency_ms: key === 'approach4' && value.decision_audit ? Math.round((value.decision_audit.latency_seconds || 0) * 1000) : null,
        detail: `Evidence: ${value.evidence_source || 'n/a'}`,
      }));
    }
    return [];
  }
  function boxHtml(s) {
    const status = String(s.status || 'PASS').toUpperCase();
    const latency = s.latency_ms == null ? '' : ` · ${escape(Number(s.latency_ms).toFixed(2))} ms`;
    return `<div class="log-box log-${escape(status)}"><div class="log-title">${escape(s.stage)}</div><div class="log-meta">${escape(status)}${latency}</div><p>${escape(s.detail)}</p></div>`;
  }
  function drawRuns() {
    const grid = document.getElementById('pipelineLogBoxes');
    if (!grid) return;
    if (!runs.length) { grid.innerHTML = '<div class="text-xs text-slate-500">No runs yet.</div>'; return; }
    grid.innerHTML = runs.map(run => `
      <div class="log-run">
        <div class="log-run-head"><span>${escape(run.title)}${run.ref ? ' · ' + escape(run.ref) : ''}</span>
          <span>${escape(run.time)} IST · server ${escape(run.serverMs ?? '–')} ms · browser ${escape(run.clientMs)} ms${run.requestId ? ' · ' + escape(run.requestId) : ''}</span></div>
        <div class="log-grid">${run.stages.map(boxHtml).join('') || '<div class="text-xs text-slate-500">No stage telemetry returned.</div>'}</div>
      </div>`).join('');
  }
  function renderRun(path, data, clientMs, title) {
    const stages = stagesFor(path, data);
    runs.unshift({
      title: title || RUN_ROUTES[path] || path, ref: data.claim_reference || (data.claim_id ? `claim #${data.claim_id}` : ''),
      time: new Date().toLocaleTimeString('en-IN', {timeZone: 'Asia/Kolkata', hour12: false}),
      serverMs: data.telemetry?.total_latency_ms ?? data.total_latency_ms ?? data.latency_ms ?? null,
      clientMs, requestId: data.request_id, stages,
    });
    runs.length = Math.min(runs.length, 6);
    latestRun = {path, request_id: data.request_id, claim_reference: data.claim_reference, telemetry: {...data.telemetry, stages}};
    drawRuns();
    const source = data.decision_audit || {};
    if (source.engine) {
      const status = document.getElementById('openrouterStatusText');
      const isFallback = source.decision_source === 'local_policy' && source.requested_provider !== 'heuristic';
      if (status) status.textContent = `Decision: ${source.model_used || source.engine}${isFallback ? ' · fallback' : ''}`;
    }
    log({status: 'COMPLETE', message: `${RUN_ROUTES[path] || path} ${data.request_id || ''} · ${stages.length} log boxes${source.provider_fallback_reason && source.requested_provider !== 'heuristic' ? ' · ' + source.provider_fallback_reason : ''}`});
  }
  // Re-open the stored execution log of a saved claim (from the audit ledger).
  window.researchShowClaimLog = async claimId => {
    try {
      const response = await originalFetch(`/api/claims/${encodeURIComponent(claimId)}/log`);
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || `HTTP ${response.status}`);
      if (!data.run_log) throw new Error('This claim was saved before run logs were recorded.');
      renderRun('/api/claims/log', {...data, telemetry: data.run_log, request_id: data.run_log.request_id}, 0, 'Stored log');
      document.getElementById('runLogPanel')?.scrollIntoView({behavior: 'smooth'});
    } catch (e) { log({status: 'ERROR', path: `/api/claims/${claimId}/log`, message: e.message}); }
  };
  async function loadServerLog() {
    try {
      const response = await originalFetch('/api/diagnostics/requests');
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || `HTTP ${response.status}`);
      const box = document.getElementById('requestLogBox');
      box.textContent = 'Server-side request log (last 100, newest last):\n' + data.items.map(i =>
        `${new Date(i.timestamp).toLocaleTimeString('en-IN', {timeZone: 'Asia/Kolkata', hour12: false})} IST  ${i.status}  ${i.method} ${i.path}  ${i.latency_ms} ms  ${i.request_id}`).join('\n');
      box.scrollTop = box.scrollHeight;
    } catch (e) { log({status: 'ERROR', path: '/api/diagnostics/requests', message: e.message}); }
  }
  function renderValidation() {
    const key = document.getElementById('validationCohort').value;
    const report = validation?.reports?.cross_paradigm_validation;
    document.getElementById('validationEvidenceDownload').classList.toggle('hidden', !report);
    const cohort = report?.cohorts?.[key];
    const rows = document.getElementById('validationModelRows');
    const summary = document.getElementById('validationSummary');
    if (!cohort) {
      summary.textContent = 'Measured cross-paradigm report has not been generated yet. Run scripts/cross_paradigm_validation.py.';
      rows.replaceChildren(); return;
    }
    summary.textContent = `${key === 'heldout_675' ? '675 held-out claims; preserve this set for evaluation.' : '100 balanced demo claims; this changes prevalence and is not a clinical trial.'} Metrics below were read from the saved measured report. Rule referral F1 is not LLM validation.`;
    const rowHtml = row => `<tr class="border-b border-slate-100"><td class="p-2 font-semibold">${escape(row.model)}</td><td class="p-2">${number(row.f1)}</td><td class="p-2">${number(row.precision)}</td><td class="p-2">${number(row.recall)}</td><td class="p-2">${number(row.pr_auc)}</td><td class="p-2">${number(row.latency_p95_ms)} ms</td></tr>`;
    rows.innerHTML = (cohort.metrics || []).map(rowHtml).join('');
    const heldout = report.cohorts.heldout_675?.metrics || [];
    document.getElementById('classicalMeasuredRows').innerHTML = heldout.filter(row => !['MLP','ResidualMLP','CNN1D','TabTransformer','Autoencoder','AgentK','DecisionRules'].includes(row.model)).map(rowHtml).join('');
    document.getElementById('allMeasuredRows').innerHTML = heldout.map(rowHtml).join('');
    const provider = validation.reports.decision_provider_validation;
    document.getElementById('providerEvidence').textContent = provider ? 'Decision-provider and failure-injection evidence available in the downloadable validation JSON. A local-rule fallback is not a successful cloud inference.' : 'Cloud adjudication has not yet been verified in this run. Offline rule decisions remain available.';
  }
  async function loadValidation() {
    try {
      const response = await fetch('/api/validation/latest');
      if (!response.ok) throw new Error('Validation report unavailable');
      validation = await response.json();
      renderValidation();
    } catch (e) { document.getElementById('validationSummary').textContent = e.message; }
  }
  async function loadDataset() {
    try {
      const response = await fetch('/api/dataset/summary');
      if (!response.ok) return;
      const data = await response.json();
      window.datasetSummary = data;
      document.getElementById('datasetEvidence').textContent = `${data.rows.toLocaleString()} claims · ${Object.entries(data.class_counts).map(([k,v]) => k+': '+v.toLocaleString()).join(' · ')} · ${data.missing_cells} missing cells · SHA-256 ${data.sha256.slice(0,16)}…`;
    } catch { document.getElementById('datasetEvidence').textContent = 'Dataset audit unavailable'; }
  }
  async function checkDownloadAvailability() {
    try {
      const response = await fetch('/api/deliverables/status');
      if (!response.ok) return;
      const data = await response.json();
      for (const item of data.items) {
        if (!item.available) document.querySelectorAll(`a[href="/api/deliverables/${item.key}"]`).forEach(link => {
          link.removeAttribute('href'); link.setAttribute('aria-disabled','true');
          link.textContent += ' (not generated)'; link.classList.add('opacity-50');
        });
      }
    } catch { /* Core claim functions do not depend on document availability. */ }
  }
  document.addEventListener('DOMContentLoaded', () => {
    document.getElementById('refreshValidation').addEventListener('click', loadValidation);
    document.getElementById('validationCohort').addEventListener('change', renderValidation);
    document.getElementById('loadServerLog')?.addEventListener('click', loadServerLog);
    document.getElementById('clearRunLog')?.addEventListener('click', () => { runs.length = 0; events.length = 0; drawRuns(); log({status: 'CLEARED'}); });
    document.getElementById('downloadRunLog').addEventListener('click', () => {
      const blob = new Blob([JSON.stringify({latest_run: latestRun, runs, requests: events}, null, 2)], {type: 'application/json'});
      const href = URL.createObjectURL(blob);
      const anchor = document.createElement('a'); anchor.href = href; anchor.download = 'claim-fraud-execution-log.json'; anchor.click();
      setTimeout(() => URL.revokeObjectURL(href), 1000);
    });
    // Navigation links are accessible without adding another competing workspace.
    const nav = document.querySelector('nav > div');
    if (nav) { const links = document.createElement('div'); links.className = 'flex gap-3 text-xs font-semibold text-blue-700'; links.innerHTML = '<a href="#aboutProjectPanel">About &amp; team</a><a href="#runLogPanel">Execution logs</a><a href="#validationPanel">Submission evidence</a>'; nav.append(links); }
    loadValidation(); loadDataset(); checkDownloadAvailability();
  });
})();
