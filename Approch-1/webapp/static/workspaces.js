(() => {
  'use strict';
  const $ = id => document.getElementById(id);
  const text = (id, value) => { $(id).textContent = value ?? ''; };
  const readable = value => String(value ?? 'Unavailable').replaceAll('_', ' ');
  const time = value => Number.isFinite(value) ? `${Math.round(value)} ms` : 'Unavailable';
  const score = value => Number.isFinite(value) ? `${(value * 100).toFixed(2)}%` : 'Unavailable';
  const status = (id, message, error = false) => {
    text(id, message);
    $(id).toggleAttribute('data-error', error);
  };
  function node(tag, value) {
    const item = document.createElement(tag);
    item.textContent = value ?? '';
    return item;
  }
  function row(...values) {
    const item = document.createElement('tr');
    item.append(...values.map(value => node('td', value)));
    return item;
  }
  async function readJSON(path, payload) {
    const response = await fetch(path, payload === undefined ? undefined : {
      method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(payload),
    });
    if (response.status === 401) { applyAuthUI(null); openAuthModal('login'); }
    const result = await response.json();
    if (!response.ok) throw new Error(formatApiError(result.detail, 'The request could not be completed.'));
    return result;
  }

  // The lab always submits one of the included examples to the real evaluator.
  const historyRows = [];
  const studioRows = [];
  let samples = [];
  let samplesLoading = false;
  let selectedRun;
  let running = false;
  let followingUp = false;
  let studioRunning = false;
  let workbookLoaded = false;

  async function showWorkbookReplay() {
    if (!$('workbook-replay').open || workbookLoaded) return;
    status('workbook-summary', 'Loading measured workbook results…');
    try {
      const data = await readJSON('/api/validation/workbook');
      const {split, workbook, metrics, checkpoints, agent_routing: agent} = data;
      text('workbook-summary', `${split.holdout} held-out claims · ${split.holdout_fraud_labels} fraud labels · ${workbook.name}`);
      $('workbook-metrics').replaceChildren(...metrics.map(model => row(
        model.model === 'AgentK' ? 'Agent K fused score' : model.model === 'DecisionRules' ? 'Local Decision referral' : model.model,
        checkpoints[model.model]?.file || 'Local policy', model.f1.toFixed(3),
        model.confusion_matrix[0][1], model.confusion_matrix[1][0],
      )));
      const [routine, manual, siu] = ['ROUTINE_REVIEW', 'MANUAL_REVIEW', 'ESCALATE_TO_SIU'].map(route => agent.routes[route] || 0);
      const handoff = data.review_handoff?.referral_matrix;
      text('workbook-routing', `Agent K routes · ${routine} routine · ${manual} manual review · ${siu} SIU. The table uses Agent K’s fused score at the 0.50 cutoff.`
        + (handoff ? ` The combined handoff referred ${handoff[1][1]} fraud labels and ${handoff[0][1]} legitimate claims.` : ''));
      $('workbook-table').hidden = false;
      workbookLoaded = true;
    } catch (error) {
      status('workbook-summary', error.message, true);
    }
  }
  window.prepareGeminiLab = async () => {
    if (samples.length || samplesLoading) return;
    samplesLoading = true;
    status('lab-status', 'Loading demo scenarios…');
    try {
      samples = await readJSON('/api/claims/samples');
      for (const id of ['lab-scenario', 'studio-scenario']) {
        $(id).replaceChildren(...samples.map(sample => new Option(sample.name, sample.id)));
      }
      describeScenario();
      status('lab-status', '');
    } catch (error) {
      status('lab-status', error.message, true);
      status('studio-status', error.message, true);
    } finally {
      samplesLoading = false;
      updateLabButtons();
      $('studio-run').disabled = !samples.length;
    }
  };
  function describeScenario() {
    text('lab-scenario-description', samples.find(sample => sample.id === $('lab-scenario').value)?.description);
  }
  function updateLabButtons() {
    $('lab-options').disabled = running || followingUp;
    $('lab-run').disabled = !samples.length || running || followingUp;
    $('lab-decision-options').disabled = running || followingUp;
    $('lab-follow-up').disabled = !selectedRun || running || followingUp;
    $('lab-model-id').disabled = $('lab-provider').value === 'heuristic';
    $('lab-question').disabled = $('lab-provider').value === 'heuristic';
    $('lab-backup').disabled = running || followingUp || $('lab-model-id').disabled || !$('lab-model-id').value;
  }
  function showHandoff(id, handoff) {
    const checks = node('ul');
    checks.className = 'study-review-checks';
    checks.append(...handoff.checks.map(check => node('li', `${check.action} (${readable(check.source)})`)));
    $(id).replaceChildren(node('h3', `Review handoff · ${readable(handoff.route)}`), node('p', handoff.reason), checks);
    if (handoff.agent_route) {
      const routes = node('p', `Agent K: ${readable(handoff.agent_route)} · Decision: ${readable(handoff.decision_route)}`);
      routes.className = 'study-muted';
      $(id).insertBefore(routes, checks);
    }
  }
  function showDecision(decision, handoff) {
    showHandoff('lab-handoff', handoff);
    text('lab-decision-summary', readable(decision.verdict));
    const source = decision.decision_source === 'live_decisions' ? decision.engine : 'Local review rules';
    const reason = decision.requested_provider !== 'heuristic' ? decision.provider_fallback_reason : '';
    const probability = Number.isFinite(decision.decision_probability) ? `Review signal ${score(decision.decision_probability)}` : '';
    text('lab-decision-source', [source, probability, reason].filter(Boolean).join(' · '));
    text('lab-decision-explanation', decision.clinical_reasoning);
  }
  function showRun(sample, result) {
    const ml = Object.entries(result.ml_evaluations || {});
    const dl = Object.entries(result.dl_evaluations?.models || {});
    const agent = result.agentic_evaluation;
    const synthesis = agent.synthesis;
    text('lab-ml-summary', `${ml.length} of 6 checkpoints scored`);
    text('lab-dl-summary', `${dl.length} of 5 networks scored`);
    text('lab-agent-summary', `${readable(agent.review_route)} · ${agent.agentic_risk_pct}% fused score`);
    text('lab-agent-narration', [synthesis?.model_used || 'Local evidence summary',
      synthesis?.evidence_summary || agent.review_reason, synthesis?.provider_fallback_reason].filter(Boolean).join(' · '));
    $('lab-model-table').replaceChildren(...[
      ...ml.map(([name, item]) => row('ML', name, item.model_version, item.feature_count, score(item.probability), time(item.latency_ms))),
      ...dl.map(([name, item]) => row(name === 'Autoencoder' ? 'DL anomaly' : 'DL', name, item.model_version, item.feature_count, score(item.probability), time(item.latency_ms))),
    ]);
    showDecision(result.decision_audit, result.review_handoff);
    historyRows.unshift(row(sample.name, readable(agent.review_route), synthesis?.model_used || 'Local evidence summary',
      readable(result.decision_audit.verdict), time(result.total_latency_ms)));
    historyRows.splice(6);
    $('lab-comparison').replaceChildren(...historyRows);
    $('lab-results').hidden = false;
  }
  async function runLab(event) {
    event.preventDefault();
    const sample = samples.find(item => item.id === $('lab-scenario').value);
    if (!sample || running || followingUp) return;
    running = true;
    selectedRun = undefined;
    $('lab-results').hidden = true;
    status('lab-followup-status', '');
    status('lab-status', `Evaluating ${sample.name.toLowerCase()}…`);
    updateLabButtons();
    try {
      const provider = $('lab-provider').value;
      const result = await readJSON('/api/evaluate', { ...sample.data, agent_reasoning: $('lab-agent').value,
        decision_provider: provider, decision_model_id: provider === 'openrouter' ? $('lab-model-id').value || undefined : undefined,
        decision_allow_backup: provider === 'openrouter' && !!$('lab-model-id').value && $('lab-backup').checked });
      selectedRun = { sample, id: result.claim_id };
      showRun(sample, result);
      status('lab-status', `${sample.name} completed in ${time(result.total_latency_ms)}. ${result.claim_reference}`);
      refreshRecentClaims();
    } catch (error) {
      status('lab-status', error.message, true);
    } finally {
      running = false;
      updateLabButtons();
    }
  }
  async function runFollowUp(event) {
    event.preventDefault();
    if (!selectedRun || running || followingUp) return;
    followingUp = true;
    updateLabButtons();
    status('lab-followup-status', 'Running the custom decision…');
    try {
      const provider = $('lab-provider').value;
      const payload = { ...selectedRun.sample.data, claim_id: selectedRun.id, decision_provider: provider,
        decision_evidence_scope: $('lab-scope').value };
      if (provider !== 'heuristic') {
        payload.decision_model_id = $('lab-model-id').value.trim() || undefined;
        payload.decision_focus = $('lab-question').value;
        payload.decision_allow_backup = !!payload.decision_model_id && $('lab-backup').checked;
      }
      const result = await readJSON('/api/decision/custom', payload);
      showDecision(result.decision_audit, result.review_handoff);
      const evidence = result.evidence_scope === 'investigation' ? 'ML, DL and Agent K' : 'ML and explanation';
      status('lab-followup-status', `${evidence} · saved to claim #${result.saved_to_claim_id}`);
      refreshRecentClaims();
    } catch (error) {
      status('lab-followup-status', error.message, true);
    } finally {
      followingUp = false;
      updateLabButtons();
    }
  }

  async function runStudio(event) {
    event.preventDefault();
    const sample = samples.find(item => item.id === $('studio-scenario').value);
    if (!sample || studioRunning) return;
    const model = $('studio-model').value;
    const requested = $('studio-model').selectedOptions[0].textContent;
    const scope = $('studio-scope').value;
    const focus = $('studio-focus').selectedOptions[0];
    const backup = !$('studio-backup').disabled && $('studio-backup').checked;
    studioRunning = true;
    $('studio-fields').disabled = $('studio-run').disabled = true;
    $('studio-backup').disabled = true;
    status('studio-status', 'Measuring evidence and running the selected decision…');
    try {
      const result = await readJSON('/api/decision/custom', {
        ...sample.data, decision_provider: model === 'heuristic' ? 'heuristic' : 'openrouter',
        decision_model_id: model && model !== 'heuristic' ? model : undefined,
        decision_evidence_scope: scope, decision_focus: focus.value, decision_allow_backup: backup,
      });
      const decision = result.decision_audit;
      const live = decision.decision_source === 'live_decisions';
      const source = live ? decision.model_used : model === 'heuristic' ? 'Local rules' : 'Local fallback';
      const probability = live ? score(decision.decision_probability) : '—';
      const timing = time(result.telemetry.total_latency_ms);
      showHandoff('studio-handoff', result.review_handoff);
      text('studio-verdict', readable(decision.verdict));
      text('studio-answer', [source, live ? `Typed probability ${probability}` : '', timing].filter(Boolean).join(' · '));
      text('studio-detail', [decision.clinical_reasoning, decision.provider_fallback_reason].filter(Boolean).join(' '));
      studioRows.unshift(row(sample.name, requested, readable(scope), focus.textContent, source, probability, timing));
      studioRows.splice(8);
      $('studio-comparison').replaceChildren(...studioRows);
      $('studio-results').hidden = false;
      status('studio-status', `${sample.name} completed.`);
    } catch (error) {
      status('studio-status', error.message, true);
    } finally {
      studioRunning = false;
      $('studio-fields').disabled = $('studio-run').disabled = false;
      updateStudioBackup();
    }
  }

  function updateStudioBackup() {
    const model = $('studio-model').value;
    $('studio-backup').disabled = studioRunning || !model || model === 'heuristic';
  }

  const libraryLinks = () => Array.from(document.querySelectorAll('.study-library-list [data-library]'));
  let preview;
  let openCount = 0;
  function address(key, page) {
    const url = new URL(location.href);
    url.searchParams.set('workspace', 'library');
    url.searchParams.set('doc', key);
    if (page > 1) url.searchParams.set('page', String(page));
    else url.searchParams.delete('page');
    url.hash = '';
    history.replaceState(null, '', url);
  }
  window.clearLibraryAddress = () => {
    const url = new URL(location.href);
    if (url.searchParams.get('workspace') !== 'library') return;
    ['workspace', 'doc', 'page'].forEach(key => url.searchParams.delete(key));
    history.replaceState(null, '', url);
  };
  function showPage(page) {
    if (!preview || !preview.pages || !Number.isInteger(page) || page < 1 || page > preview.pages) return;
    const image = $('library-image');
    const label = preview.kind === 'slides' ? 'Slide' : 'Page';
    const description = `${label} ${page} of ${preview.pages}`;
    $('library-page').value = String(page);
    $('library-prev').disabled = page === 1;
    $('library-next').disabled = page === preview.pages;
    image.hidden = true;
    image.alt = `${preview.title} · ${description}`;
    status('library-status', `Loading ${description.toLowerCase()}…`);
    image.onload = () => { image.hidden = false; status('library-status', description); };
    image.onerror = () => status('library-status', 'The preview image could not be loaded.', true);
    image.src = `${preview.path}/page/${page}`;
    address(preview.key, page);
  }
  function showText(info) {
    const container = $('library-text');
    if (info.kind === 'word') {
      container.replaceChildren(...info.blocks.map(block => {
        if (block.kind !== 'table') return node(block.kind === 'heading' ? 'h4' : 'p', block.text);
        const table = node('table');
        table.className = 'study-table';
        const body = table.createTBody();
        body.append(...block.rows.map(cells => row(...cells)));
        return table;
      }));
    } else {
      container.replaceChildren(node('pre', info.text));
    }
    container.hidden = false;
  }
  window.openSubmissionLibrary = async (key = 'paper', page = 1) => {
    const bill = /^bill-(\d+|BENCH-\d+)$/.exec(key);
    const dossier = /^dossier-(\d+)$/.exec(key);
    if (!bill && !dossier && !libraryLinks().some(link => link.dataset.library === key)) key = 'paper';
    const path = bill ? `/api/benchmark/bills/${bill[1]}/preview`
      : dossier ? `/api/claims/${dossier[1]}/dossier/preview` : `/api/library/${encodeURIComponent(key)}`;
    const current = ++openCount;
    const image = $('library-image');
    image.onload = image.onerror = null;
    image.hidden = true;
    $('library-text').hidden = true;
    $('library-controls').hidden = true;
    preview = undefined;
    switchWorkspace('library');
    closeBenchmarkModal();
    if (bill || dossier) {
      closeBillsModal();
      closeBatchModal();
      closeMyHistoryModal();
    }
    address(key, page);
    libraryLinks().forEach(link => {
      if (link.dataset.library === key) link.setAttribute('aria-current', 'page');
      else link.removeAttribute('aria-current');
    });
    status('library-status', 'Loading document…');
    try {
      const info = await readJSON(path);
      if (current !== openCount) return;
      preview = { ...info, key, path };
      text('library-title', info.title);
      if (info.pages) {
        const label = info.kind === 'slides' ? 'Slide' : 'Page';
        $('library-page').replaceChildren(...Array.from({ length: info.pages }, (_, i) => new Option(`${label} ${i + 1}`, String(i + 1))));
        $('library-controls').hidden = false;
        showPage(Math.max(1, Math.min(page || 1, info.pages)));
      } else {
        showText(info);
        status('library-status', info.kind === 'word' ? 'Word text and tables' : '');
      }
    } catch (error) {
      if (current === openCount) status('library-status', error.message, true);
    }
  };
  $('lab-form').addEventListener('submit', runLab);
  $('studio-form').addEventListener('submit', runStudio);
  $('studio-model').addEventListener('change', updateStudioBackup);
  $('workbook-replay').addEventListener('toggle', showWorkbookReplay);
  $('lab-decision-form').addEventListener('submit', runFollowUp);
  $('lab-scenario').addEventListener('change', describeScenario);
  $('lab-provider').addEventListener('change', updateLabButtons);
  $('lab-model-id').addEventListener('change', updateLabButtons);
  $('library-prev').addEventListener('click', () => showPage(Number($('library-page').value) - 1));
  $('library-next').addEventListener('click', () => showPage(Number($('library-page').value) + 1));
  $('library-page').addEventListener('change', () => showPage(Number($('library-page').value)));
  document.addEventListener('click', event => {
    const link = event.target.closest('a[data-library]');
    if (!link || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    void window.openSubmissionLibrary(link.dataset.library);
    window.scrollTo(0, 0);
  });
  const params = new URLSearchParams(location.search);
  if (params.get('workspace') === 'library') void window.openSubmissionLibrary(params.get('doc') || 'paper', Number(params.get('page')));
  if (params.get('workspace') === 'gemini') switchWorkspace('gemini');
  if (params.get('workspace') === 'decision') switchWorkspace('decision');
})();
