/* Claim Intelligence, Case Queue and Research Audit workspaces. All data is rendered with textContent. */
(() => {
  'use strict';
  const $ = id => document.getElementById(id);
  const FIELDS = ['ClaimAmount', 'PatientIncome', 'PatientAge', 'PatientGender', 'PatientMaritalStatus',
    'PatientEmploymentStatus', 'ProviderSpecialty', 'ClaimType', 'ClaimSubmissionMethod', 'ClaimDate'];
  const NUMERIC = new Set(['ClaimAmount', 'PatientIncome', 'PatientAge']);
  const pct = (v, digits = 1) => Number.isFinite(v) ? `${(v * 100).toFixed(digits)}%` : 'n/a';
  const num = (v, digits = 3) => Number.isFinite(v) ? v.toFixed(digits) : 'n/a';
  const money = v => Number.isFinite(v) ? v.toLocaleString('en-IN', {maximumFractionDigits: 2}) : 'n/a';
  const readable = v => String(v ?? '').replaceAll('_', ' ');
  let samples = [];
  let lastClaim = null;
  let documentFacts = null;
  let assessedDocumentFacts = null;
  let claimRevision = 0;
  let documentBusy = false;
  let busy = false;
  let currentCase = null;
  let researchLoaded = false;
  let researchLoading = false;

  function el(tag, text, className) {
    const node = document.createElement(tag);
    if (text !== undefined && text !== null) node.textContent = String(text);
    if (className) node.className = className;
    return node;
  }
  function row(...cells) {
    const tr = document.createElement('tr');
    cells.forEach(cell => tr.append(cell instanceof Node ? (() => { const td = el('td'); td.append(cell); return td; })() : el('td', cell)));
    return tr;
  }
  function status(id, message, error = false) {
    const node = $(id);
    if (!node) return;
    node.textContent = message || '';
    node.toggleAttribute('data-error', !!error);
  }
  function errorText(detail, fallback) {
    if (typeof window.formatApiError === 'function') return window.formatApiError(detail, fallback);
    if (typeof detail === 'string') return detail;
    if (Array.isArray(detail)) return detail.map(d => `${(d.loc || []).slice(1).join('.')}: ${d.msg}`).join('; ');
    return fallback;
  }
  async function api(path, options) {
    const response = await fetch(path, options);
    if (response.status === 401) {
      window.applyAuthUI?.(null);
      window.openAuthModal?.('login');
    }
    const type = response.headers.get('content-type') || '';
    const data = type.includes('json') ? await response.json() : await response.text();
    if (!response.ok) throw new Error(errorText(data?.detail, `Request failed (HTTP ${response.status})`));
    return data;
  }
  const postJSON = (path, body) => api(path, {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(body)});

  // ------------------------------------------------------------------ Claim Intelligence
  function readClaim() {
    const claim = {};
    for (const field of FIELDS) {
      const input = $(`intel-${field}`);
      const value = input.value.trim();
      const label = input.closest('label').firstChild.textContent.trim();
      if (!value) throw new Error(`${label} is required.`);
      if (NUMERIC.has(field)) {
        const number = Number(value);
        if (!Number.isFinite(number) || number < 0 || number > (field === 'PatientAge' ? 120 : 1e9)) {
          throw new Error(`${label} must be a finite number between 0 and ${field === 'PatientAge' ? 120 : '1,000,000,000'}.`);
        }
        if (field === 'PatientAge' && !Number.isInteger(number)) throw new Error('Member age must be a whole number.');
        claim[field] = number;
      } else claim[field] = value;
    }
    return claim;
  }
  function clearAssessment() {
    lastClaim = null;
    assessedDocumentFacts = null;
    $('intel-results').hidden = true;
    $('intel-open-case').disabled = true;
    status('intel-case-status', '');
  }
  function clearDocument(message = '') {
    documentFacts = null;
    $('intel-doc-result').hidden = true;
    status('intel-doc-status', message);
  }
  function claimChanged() {
    claimRevision += 1;
    clearAssessment();
    clearDocument('Claim changed. Analyse the attached document again before using its findings.');
    status('intel-status', 'Claim changed. Assess it to update the result.');
  }
  function fillClaim(data) {
    claimChanged();
    for (const field of FIELDS) if (data[field] !== undefined) $(`intel-${field}`).value = data[field];
  }
  async function prepareIntel() {
    if (samples.length) return;
    try {
      samples = await api('/api/claims/samples');
      $('intel-scenario').replaceChildren(...samples.map(s => new Option(s.name, s.id)));
      fillClaim(samples[0].data);
    } catch (error) {
      status('intel-status', error.message, true);
    }
  }
  function sevClass(severity) { return `intel-sev intel-sev-${String(severity).toLowerCase()}`; }

  function renderShap(shap) {
    const box = $('intel-shap');
    const fields = shap.fields.filter(f => f.direction !== 'neutral').slice(0, 8);
    const scale = Math.max(...fields.map(f => Math.abs(f.log_odds)), 0.01);
    box.replaceChildren(...fields.map(f => {
      const line = el('div', null, 'intel-shap-row');
      const label = el('span', `${f.label} = ${f.value}`, 'intel-shap-label');
      const track = el('span', null, 'intel-shap-track');
      const bar = el('span', null, `intel-shap-bar ${f.log_odds > 0 ? 'up' : 'down'}`);
      bar.style.width = `${Math.max(2, Math.abs(f.log_odds) / scale * 100)}%`;
      track.append(bar);
      line.append(label, track, el('span', `${f.log_odds > 0 ? '+' : ''}${f.log_odds.toFixed(2)}`, 'intel-shap-value'));
      return line;
    }));
    $('intel-shap-note').textContent = `Base ${num(shap.base_log_odds, 2)} log-odds → claim ${num(shap.margin_log_odds, 2)}. `
      + `Contributions add up exactly (error ${shap.additivity_error.toExponential(1)}). Red raises the score, green lowers it.`;
  }

  function renderAssessment(data) {
    const route = data.route;
    $('intel-route').textContent = readable(route.route);
    $('intel-route').dataset.route = route.route;
    $('intel-route-detail').textContent = `Priority ${route.priority} · first action within ${route.sla_hours} h`;
    $('intel-prob').textContent = num(data.probability, 4);
    $('intel-prob-detail').textContent = `${data.model.calibration_served} score · threshold ${num(data.threshold, 3)} · ${data.model_flag ? 'model refers' : 'model does not refer'} · no externally validated fraud probability`;
    const c = data.conformal;
    $('intel-conformal').textContent = c.available ? `{${c.labels.join(', ')}}` : 'Unavailable';
    $('intel-conformal-detail').textContent = c.available
      ? `Nominal target ${pct(c.coverage_target, 0)}${c.empty ? ' · empty set: manual review required' : c.ambiguous ? ' · both labels: human review' : ' · single label'} · no coverage guarantee`
        + (c.limitation ? ` · ${c.limitation}` : '')
      : 'Empirical set unavailable: manual review required.';
    $('intel-cost').textContent = `${money(data.expected_loss)} vs ${money(data.investigation_cost)}`;
    $('intel-cost-detail').textContent = `Unvalidated score × amount proxy ${data.bayes_review ? '≥' : '<'} assumed review cost. This does not establish expected loss or savings.`;
    const limit = $('intel-limit');
    limit.textContent = data.model_limit ? `Model limit: ${data.model_limit}` : '';
    limit.hidden = !data.model_limit;
    renderShap(data.treeshap);
    $('intel-cf').replaceChildren(...data.counterfactuals.map(cf => el('li', cf.detail)));
    $('intel-reasons').replaceChildren(...route.reasons.map(r => el('li', r)));
    $('intel-ruleset').textContent = `${data.rules.ruleset} v${data.rules.version} · rule risk ${data.rules.rule_risk_pct}%`;
    $('intel-rules').replaceChildren(...(data.rules.fired.length ? data.rules.fired.map(r => row(
      `${r.id} ${readable(r.code.replace(/^(RULE|DOC)_/, ''))}`, el('span', r.severity, sevClass(r.severity)), r.detail, r.action, r.policy_refs.join(', ')))
      : [row('No rule fired', '', '', '', '')]));
    $('intel-query').textContent = `Retrieval query: “${data.policy_evidence.query}”`;
    $('intel-clauses').replaceChildren(...data.policy_evidence.clauses.map(clause => {
      const card = el('article', null, 'intel-clause');
      card.append(el('h4', `${clause.chunk_id} · ${clause.heading}`),
        el('p', clause.text.length > 420 ? `${clause.text.slice(0, 420)}…` : clause.text),
        el('p', `${clause.doc_title} · ${clause.why === 'rule_reference' ? `cited by ${clause.rules.join(', ')}` : `retrieved (rank ${clause.rank})`}`, 'study-muted'));
      return card;
    }));
    const explanation = data.explanation;
    $('intel-engine').textContent = `· ${explanation.engine}${explanation.llm_attempt && explanation.llm_attempt.status !== 'ok' ? ` (Gemini ${explanation.llm_attempt.status}: ${explanation.llm_attempt.reason})` : ''}`;
    $('intel-reviewer').replaceChildren(...explanation.reviewer_summary.map(line => el('li', line)));
    const check = explanation.citation_check;
    $('intel-citations').textContent = check ? `Citations ${check.valid ? 'verified' : 'NOT verified'}: ${check.citations.join(', ')}` : '';
    $('intel-letter').textContent = explanation.member_letter;
    $('intel-results').hidden = false;
    status('intel-case-status', '');
  }

  async function runAssess(event) {
    event.preventDefault();
    if (busy) return;
    clearAssessment();
    if (documentBusy) { status('intel-status', 'Wait for document analysis to finish.', true); return; }
    busy = true;
    $('intel-run').disabled = true;
    status('intel-status', 'Scoring, explaining and retrieving policy evidence…');
    try {
      const claim = readClaim();
      const revision = claimRevision;
      const facts = documentFacts ? {...documentFacts} : null;
      const body = {claim, explanation_mode: $('intel-explanation').value};
      if (facts) body.document_facts = facts;
      const data = await postJSON('/api/intel/assess', body);
      if (revision !== claimRevision) { status('intel-status', 'Claim changed during assessment. Assess it again.'); return; }
      renderAssessment(data);
      lastClaim = claim;
      assessedDocumentFacts = facts;
      $('intel-open-case').disabled = false;
      status('intel-status', `Assessed in ${data.telemetry.total_latency_ms} ms${facts ? ' with document facts' : ''}.`);
    } catch (error) {
      status('intel-status', error.message, true);
    } finally {
      busy = false;
      $('intel-run').disabled = false;
    }
  }

  async function analyzeDocument() {
    if (documentBusy || busy) return;
    const file = $('intel-file').files[0];
    if (!file) { status('intel-doc-status', 'Choose a PDF, PNG or JPEG file first.', true); return; }
    if (file.size > 10 * 1024 * 1024) { status('intel-doc-status', 'The file must be at most 10 MB.', true); return; }
    clearAssessment();
    clearDocument();
    documentBusy = true;
    $('intel-analyze-doc').disabled = true;
    try {
      const revision = claimRevision;
      const form = new FormData();
      form.append('file', file);
      form.append('claim_json', JSON.stringify(readClaim()));
      form.append('allow_cloud_vlm', $('intel-cloud').checked ? 'true' : 'false');
      status('intel-doc-status', 'Analysing document…');
      const data = await api('/api/documents/analyze', {method: 'POST', body: form});
      if (revision !== claimRevision || file !== $('intel-file').files[0]) {
        clearDocument('Claim or document changed during analysis. Analyse it again.');
        return;
      }
      documentFacts = Object.fromEntries(Object.entries(data.facts).filter(([key]) =>
        ['doc_amount_difference_ratio', 'doc_duplicate', 'doc_line_items_mismatch', 'doc_tamper_signal_count'].includes(key)));
      $('intel-doc-verdict').textContent = readable(data.verdict);
      $('intel-doc-integrity').textContent = `${data.integrity_score} / 100`;
      $('intel-doc-text').textContent = data.text_layer ? `Text layer · ${data.pages} page(s)` : `No text layer · ${data.vlm?.status || ''}`;
      $('intel-doc-stored').textContent = data.stored;
      $('intel-doc-checks').replaceChildren(...(data.checks.length ? data.checks.map(c => row(c.check, el('span', c.status, `intel-check intel-check-${c.status.toLowerCase()}`), c.detail))
        : [row('No checks available', '', '')]));
      $('intel-doc-signals').replaceChildren(...data.signals.map(s => el('li', `${s.severity} · ${s.signal}: ${s.detail}`)));
      const fields = Object.entries(data.extracted).filter(([key]) => key !== 'line_items');
      if (data.extracted.line_items) fields.push(['line_items', `${data.extracted.line_items.length} itemized line(s)`]);
      $('intel-doc-fields').replaceChildren(...fields.map(([key, value]) => row(readable(key), Array.isArray(value) ? value.join(', ') : value, data.field_sources[key] || '')));
      $('intel-doc-note').textContent = [data.label_banner_removed ? 'The benchmark ground-truth banner was removed before extraction.' : '',
        data.vlm && data.vlm.status !== 'ok' && data.vlm.reason ? `Vision model: ${data.vlm.reason}` : ''].filter(Boolean).join(' ');
      $('intel-doc-result').hidden = false;
      status('intel-doc-status', 'Document facts will be included in the next assessment.');
    } catch (error) {
      status('intel-doc-status', error.message, true);
    } finally {
      documentBusy = false;
      $('intel-analyze-doc').disabled = false;
    }
  }

  async function openCaseFromAssessment(event) {
    event.preventDefault();
    if (!lastClaim) return;
    $('intel-open-case').disabled = true;
    status('intel-case-status', 'Opening case…');
    try {
      const body = {claim: lastClaim};
      if (assessedDocumentFacts) body.document_facts = assessedDocumentFacts;
      const assignee = $('intel-assignee').value.trim();
      const note = $('intel-note').value.trim();
      if (assignee) body.assignee = assignee;
      if (note) body.note = note;
      const data = await postJSON('/api/cases', body);
      status('intel-case-status', `${data.case.case_reference} opened · ${readable(data.case.status)} · ${data.case.priority}`);
      if (!$('ws-panel-cases').classList.contains('hidden')) loadCases();
    } catch (error) {
      status('intel-case-status', error.message, true);
    } finally {
      $('intel-open-case').disabled = !lastClaim;
    }
  }

  // ------------------------------------------------------------------ Case Queue
  async function loadMetrics() {
    try {
      const m = await api('/api/cases/metrics');
      $('cases-open').textContent = m.open;
      $('cases-priority').textContent = Object.entries(m.open_by_priority).map(([p, n]) => `${p}: ${n}`).join(' · ');
      $('cases-sla').textContent = m.sla_breached;
      $('cases-risk').textContent = money(m.amount_at_risk_open);
      $('cases-precision').textContent = m.referral_precision == null ? 'n/a' : pct(m.referral_precision);
      $('cases-closed').textContent = `${m.closed} closed · median ${m.median_hours_to_close ?? 'n/a'} h to close`;
    } catch (error) {
      status('cases-status', error.message, true);
    }
  }
  async function loadCases() {
    status('cases-status', 'Loading cases…');
    try {
      const filter = $('cases-filter').value;
      const data = await api(`/api/cases${filter ? `?status=${encodeURIComponent(filter)}` : ''}`);
      $('cases-table').replaceChildren(...data.cases.map(c => {
        const link = el('button', c.case_reference, 'intel-link');
        link.type = 'button';
        link.addEventListener('click', () => openCase(c.id));
        const due = c.closed_at ? 'closed' : `${c.hours_to_due} h${c.sla_breached ? ' · BREACHED' : ''}`;
        const tr = row(link, el('span', c.priority, `intel-pri intel-pri-${c.priority.toLowerCase()}`), readable(c.status), readable(c.route),
          money(c.amount), num(c.risk_probability, 3), due, c.assignee || '');
        if (c.sla_breached) tr.className = 'intel-breached';
        return tr;
      }));
      status('cases-status', data.count ? `${data.count} case(s)` : 'No cases yet. Assess a claim in Claim Intelligence and open a case.');
      loadMetrics();
    } catch (error) {
      status('cases-status', error.message, true);
    }
  }
  async function openCase(id) {
    status('case-status', '');
    try {
      const c = await api(`/api/cases/${id}`);
      currentCase = c;
      $('case-title').textContent = `${c.case_reference} · ${readable(c.status)} · ${c.priority}`;
      $('case-meta').textContent = `Created by ${c.created_by} · assignee ${c.assignee || 'none'} · due ${c.sla_due_at}${c.sla_breached ? ' (breached)' : ''}`;
      const a = c.assessment || {};
      const items = [
        `Model score ${num(a.probability, 4)} (threshold ${num(a.threshold, 3)}); unvalidated score-weighted amount ${money(a.expected_loss)} vs assumed review cost ${money(a.investigation_cost)}`,
        `Conformal set {${(a.conformal?.labels || []).join(', ')}}`,
        `Reason codes: ${(c.reason_codes || []).join(', ') || 'none'}`,
        ...(a.rules || []).map(r => `${r.id} ${r.severity}: ${r.detail} [${r.policy_refs.join(', ')}]`),
        ...(a.top_drivers || []).slice(0, 3).map(f => `TreeSHAP: ${f.label} ${f.value} ${f.direction} the score (${f.log_odds > 0 ? '+' : ''}${f.log_odds})`),
        `Claim: ${money(c.claim.ClaimAmount)} ${c.claim.ClaimType} · ${c.claim.ProviderSpecialty} · income ${money(c.claim.PatientIncome)} · age ${c.claim.PatientAge}`,
      ];
      $('case-assessment').replaceChildren(...items.map(text => el('li', text)));
      $('case-events').replaceChildren(...c.events.map(e => {
        const li = el('li');
        li.append(el('strong', `${e.created_at.replace('T', ' ').slice(0, 19)} · ${e.actor} · ${readable(e.event_type)}`),
          el('span', [e.from_status && e.to_status ? `${readable(e.from_status)} → ${readable(e.to_status)}` : '', e.note].filter(Boolean).join(' · ')));
        return li;
      }));
      $('case-to').replaceChildren(...c.allowed_transitions.map(s => new Option(readable(s), s)));
      $('case-transition-form').hidden = !c.allowed_transitions.length;
      $('case-detail').hidden = false;
      $('case-detail').scrollIntoView({behavior: 'smooth', block: 'start'});
    } catch (error) {
      status('cases-status', error.message, true);
    }
  }
  async function caseAction(event, path, body, after) {
    event.preventDefault();
    if (!currentCase) return;
    status('case-status', 'Saving…');
    try {
      await postJSON(`/api/cases/${currentCase.id}/${path}`, body());
      after?.();
      await openCase(currentCase.id);
      await loadCases();
      status('case-status', 'Saved.');
    } catch (error) {
      status('case-status', error.message, true);
    }
  }

  // ------------------------------------------------------------------ Research and governance
  async function loadResearch() {
    if (researchLoaded || researchLoading) return;
    researchLoading = true;
    status('research-status', 'Loading audit evidence…');
    try {
      const audit = await api('/api/research/audit');
      $('research-finding').textContent = `${audit.shortcut_audit.finding} ${audit.shortcut_audit.implication || ''}`;
      $('research-tree').textContent = audit.shortcut_audit.tree;
      $('research-shortcut').hidden = false;
      const design = audit.cross_validation.design;
      $('research-cv-design').textContent = `· ${design.folds} folds · ${design.confidence_interval}`;
      $('research-cv').replaceChildren(...audit.cross_validation.summary.map(r => row(readable(r.feature_set), r.model,
        `${num(r.ap.mean)} [${num(r.ap.ci95[0])}, ${num(r.ap.ci95[1])}]`, num(r.roc_auc.mean), num(r.f1.mean),
        `${num(r.ece_raw.mean)} → ${num(r.ece_calibrated.mean)}`, num(r.savings_bayes.mean), r.savings_amount_only ? num(r.savings_amount_only.mean) : 'n/a')));
      $('research-figures').replaceChildren(...audit.figure_urls.map(url => {
        const figure = el('figure', null, 'study-card');
        const img = el('img');
        img.src = url; img.loading = 'lazy';
        img.alt = readable(url.split('/').pop().replace('.png', ''));
        figure.append(img, el('figcaption', img.alt, 'study-muted'));
        return figure;
      }));
      const conformalRows = [];
      const addLevels = (label, levels) => (levels || []).forEach(l => conformalRows.push(row(label, l.alpha, pct(l.coverage_fraud), pct(l.coverage_legitimate), pct(l.ambiguous_rate))));
      addLevels('Intake XGBoost (historical filled sets)', audit.holdout.conformal.levels);
      addLevels('No-amount XGBoost (historical filled sets)', audit.holdout.conformal.weak_signal_no_amount?.levels);
      $('research-conformal').replaceChildren(...conformalRows);
      $('research-fairness').replaceChildren(...Object.entries(audit.holdout.fairness).map(([k, f]) => row(k, num(f.demographic_parity_difference),
        num(f.equal_opportunity_difference), num(f.equalized_odds_difference))));
      status('research-status', `Audit generated ${audit.generated_utc} by ${audit.script}.`);
      researchLoaded = true;
    } catch (error) {
      status('research-status', error.message, true);
    } finally {
      researchLoading = false;
    }
    api('/api/rules/backtest').then(bt => {
      $('research-rules-note').textContent = bt.note;
      $('research-rules').replaceChildren(...bt.test_split.rules.map(r => row(`${r.id} ${readable(r.code.replace(/^RULE_/, ''))}`, r.severity, r.hits,
        r.precision == null ? 'n/a' : pct(r.precision), r.recall == null ? 'n/a' : pct(r.recall), r.lift == null ? 'n/a' : num(r.lift, 2))));
    }).catch(error => { researchLoaded = false; status('research-rules-note', error.message, true); });
    api('/api/governance/registry').then(reg => {
      $('research-registry').replaceChildren(...reg.models.map(m => row(m.family, m.model, m.feature_count,
        m.present ? `${m.sha256.slice(0, 12)}…` : 'missing', m.evaluation ? num(m.evaluation.test_f1) : '')));
    }).catch(error => { researchLoaded = false; status('research-status', error.message, true); });
    loadDrift();
  }
  async function loadDrift() {
    try {
      const d = await api(`/api/governance/drift?cohort=${$('research-drift-cohort').value}`);
      $('research-drift-status').textContent = d.status === 'insufficient_data' ? d.message
        : `${d.current_claims} claims vs ${d.reference_claims} training claims · overall: ${d.status} (worst ${d.worst_feature}). ${d.policy}`;
      $('research-drift').replaceChildren(...d.features.map(f => row(f.feature, num(f.psi, 4), f.band)));
    } catch (error) {
      $('research-drift-status').textContent = error.message;
    }
  }
  async function searchKnowledge(event) {
    event.preventDefault();
    const q = $('research-query').value.trim();
    if (q.length < 2) return;
    try {
      const data = await api(`/api/knowledge/search?q=${encodeURIComponent(q)}&k=5`);
      $('research-search-status').textContent = `${data.hits.length} clause(s) in ${data.latency_ms} ms · ${data.method}`;
      $('research-hits').replaceChildren(...data.hits.map(h => {
        const card = el('article', null, 'intel-clause');
        card.append(el('h4', `${h.chunk_id} · ${h.heading}`), el('p', h.text),
          el('p', `${h.doc_title} · RRF ${h.rrf_score} · BM25 rank ${h.bm25_rank ?? '–'} · TF-IDF rank ${h.tfidf_rank ?? '–'}`, 'study-muted'));
        return card;
      }));
    } catch (error) {
      $('research-search-status').textContent = error.message;
    }
  }

  // ------------------------------------------------------------------ wiring
  window.prepareOperationsWorkspace = name => {
    if (name === 'intel') prepareIntel();
    if (name === 'cases') loadCases();
    if (name === 'research') loadResearch();
  };
  $('intel-form').addEventListener('submit', runAssess);
  FIELDS.forEach(field => $(`intel-${field}`).addEventListener('input', claimChanged));
  $('intel-scenario').addEventListener('change', () => {
    const sample = samples.find(s => s.id === $('intel-scenario').value);
    if (sample) fillClaim(sample.data);
  });
  $('intel-analyze-doc').addEventListener('click', analyzeDocument);
  $('intel-file').addEventListener('change', () => { claimRevision += 1; clearAssessment(); clearDocument(); });
  $('intel-case-form').addEventListener('submit', openCaseFromAssessment);
  $('cases-filter').addEventListener('change', loadCases);
  $('case-transition-form').addEventListener('submit', event => caseAction(event, 'transition', () => ({
    to_status: $('case-to').value, reason: $('case-reason').value.trim(), evidence: $('case-evidence').value.trim() || undefined,
  }), () => { $('case-reason').value = ''; $('case-evidence').value = ''; }));
  $('case-note-form').addEventListener('submit', event => caseAction(event, 'notes', () => ({note: $('case-note').value.trim()}),
    () => { $('case-note').value = ''; }));
  $('case-assign-form').addEventListener('submit', event => caseAction(event, 'assign', () => ({username: $('case-assign').value.trim()}),
    () => { $('case-assign').value = ''; }));
  $('research-drift-cohort').addEventListener('change', loadDrift);
  $('research-search-form').addEventListener('submit', searchKnowledge);
  const workspace = new URLSearchParams(location.search).get('workspace');
  if (['intel', 'cases', 'research'].includes(workspace)) window.switchWorkspace?.(workspace);
})();
