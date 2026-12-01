import fs from 'node:fs/promises';
import path from 'node:path';
import {fileURLToPath, pathToFileURL} from 'node:url';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..');
const build = path.join(root, 'submission', '.build', 'defense');
const modules = process.env.RUNTIME_NODE_MODULES;
const skill = process.env.PRESENTATION_SKILL_DIR;
const python = process.env.RUNTIME_PYTHON;
if (!modules || !skill || !python) throw new Error('Set the bundled presentation runtime paths first.');
const {Presentation, PresentationFile} = await import(pathToFileURL(path.join(modules, '@oai/artifact-tool/dist/artifact_tool.mjs')).href);
const {finalizePresentation} = await import(pathToFileURL(path.join(skill, 'container_tools/artifact_tool_utils.mjs')).href);

const evidence = 'Approch-1/evaluation/cross_paradigm_validation.json';
const benchmark = JSON.parse(await fs.readFile(path.join(root, evidence), 'utf8'));
const live = JSON.parse(await fs.readFile(path.join(root, 'Approch-1/evaluation/live_system_validation.json'), 'utf8'));
const provider = JSON.parse(await fs.readFile(path.join(root, 'Approch-1/evaluation/decision_provider_validation.json'), 'utf8'));
const browser = JSON.parse(await fs.readFile(path.join(root, 'Approch-1/evaluation/browser_validation.json'), 'utf8'));
const stress = JSON.parse(await fs.readFile(path.join(root, 'Approch-1/evaluation/concurrency_stress_test_results.json'), 'utf8'));
const ablations = JSON.parse(await fs.readFile(path.join(root, 'submission/results/metrics.json'), 'utf8'));
const test = benchmark.cohorts.heldout_675;
const model = name => test.metrics.find(row => row.model === name);
const f = value => value == null ? '—' : value.toFixed(3);
const ms = value => `${Math.round(value)} ms`;
const deck = Presentation.create({slideSize: {width: 1280, height: 720}});
const colors = {paper:'#FAF9F5', ink:'#152F3A', muted:'#49606B', blue:'#174E62', line:'#CFDBD9', band:'#EBF2F0', white:'#FFFFFF'};
deck.theme.defaultFont = 'Arial';

function text(slide, value, left, top, width, height, fontSize = 28, color = colors.ink, bold = false) {
  const box = slide.shapes.add({geometry:'textbox', position:{left,top,width,height}, fill:'none', line:{fill:'none',width:0}});
  box.text = value;
  box.text.style = {typeface:'Arial',fontSize,color,bold};
  return box;
}
function slide(title, subtitle = '', source = evidence) {
  const item = deck.slides.add();
  item.background.fill = colors.paper;
  text(item,title,64,42,1150,66,43,colors.ink,true);
  if (subtitle) text(item,subtitle,66,110,1150,52,23,colors.muted);
  text(item,String(deck.slides.items.length).padStart(2,'0'),1170,674,50,24,16,colors.muted);
  item.speakerNotes.text = `Project evidence: ${source}`;
  return item;
}
function lines(item, paragraphs, start = 180, step = 105) {
  paragraphs.forEach((paragraph,index) => text(item,paragraph,70,start + index*step,1128,step-12));
}
function table(item, headers, rows, height = 375) {
  const values = [headers,...rows];
  const grid = item.tables.add({rows:values.length,columns:headers.length,left:70,top:177,width:1140,height,values});
  grid.borders.assign({style:'solid',fill:colors.line,width:1});
  for (let row=0; row<values.length; row++) {
    for (let col=0; col<headers.length; col++) {
      const cell=grid.getCell(row,col);
      cell.fill=row===0 ? colors.blue : row%2 ? colors.paper : colors.band;
      cell.text.style={typeface:'Arial',fontSize:22,color:row===0?colors.white:colors.ink,bold:row===0};
    }
  }
}
function modelTable(item, names) {
  table(item,['Model','F1','Average precision','Recall'],names.map(name => {
    const row = model(name);
    return [name,f(row.f1),f(row.pr_auc),f(row.recall)];
  }));
}
async function picture(item, filename, alt) {
  const image = await fs.readFile(path.join(root,'Approch-1/paper/figures',filename));
  item.images.add({blob:image,contentType:'image/png',alt,fit:'contain',position:{left:146,top:160,width:980,height:500}});
}

const cover = deck.slides.add();
cover.background.fill = colors.blue;
text(cover,'Health insurance claim\nfraud detection',68,112,1115,187,69,colors.white,true);
text(cover,'IIIT Dharwad · B.Tech DSAI Mini-Project 2',73,330,1115,54,32,colors.white);
text(cover,'J. Ganesh (23BDS024) · B. Varshith (23BDS011)\nM. Jagadeshwar (23BDS033) · Adviser: Prof. Ramesh Athe',73,446,1125,95,26,colors.white);
cover.speakerNotes.text = 'Introduce the four approaches and the local review workflow.';

lines(slide('The review problem','A 6% fraud rate makes accuracy alone misleading.'),[
  'The workbook contains 4,500 claims: 4,230 legitimate and 270 labeled fraud.',
  'An always-legitimate classifier is 94% accurate and finds zero fraud.',
  'We report precision, recall, F1 and average precision on the same held-out cases.',
]);

const data = slide('Dataset and feature contract','The scaler and encoder are fitted on the training split.');
table(data,['Split','Claims','Purpose'],[['Training','3,150','Fit the models and neighbor index'],['Validation','675','Select model settings and thresholds'],['Held-out test','675','Measure final performance']],260);
text(data,'Eleven intake fields yield 29 features. ClaimStatus and outcome labels are excluded.',71,493,1130,84,27);

lines(slide('Local system architecture','One research portal runs all approaches.'),[
  'FastAPI :8001 evaluates a claim, shows the evidence and saves review logs to SQLite.',
  'React :5173 uses Node :3000 and FastAPI :8000 for checkpoint inference.',
  'The separate Agentic API :8020 supplies the gateway’s audit chain.',
  'The reviewer chooses local rules or a configured cloud provider.',
],170,100);

modelTable(slide('Classical model results','Fixed held-out split of 675 claims with 40 fraud labels.'),['LogisticRegression','RandomForest','XGBoost','SVM','GradientBoosting','DenseMLP']);
modelTable(slide('PyTorch model results','The Autoencoder uses reconstruction error as an anomaly score.'),['MLP','ResidualMLP','CNN1D','TabTransformer','Autoencoder']);

lines(slide('Agent K investigation','Seven core tools and an optional amount sensitivity check.'),[
  'The agent reads the claim, scores the 29- and 28-feature models and applies the study rules.',
  'It retrieves five neighbors from the 3,150 training claims and compares measured signals.',
  'Disagreement can trigger a second tree score at the specialty and claim type’s training median.',
  'The review route and tool timings appear alongside the score.',
],170,100);

const decision = slide('Decision model and fallback','Every output is a recommendation for human review.','Approch-1/evaluation/decision_provider_validation.json and browser_validation.json');
const cloud = browser.account_only.cloud_test;
lines(decision,[
  'The full run sends measured model scores, XAI factors and selected Agent K evidence to the chosen cloud model.',
  'A valid reply contains a verdict, rationale, screening indicators and recommended actions.',
  `OpenRouter returned HTTP ${cloud.openrouter_status} in the browser. Groq returned a valid decision in ${ms(cloud.decision_stage_ms)} for the full decision stage.`,
  `${provider.offline_tests.run} offline provider checks covered response validation, timeouts, rate limits and fallback.`,
],170,103);

await picture(slide('Execution logs','Each completed stage records its source, status and measured time.'),'browser_provider_failover.png','Browser screenshot showing OpenRouter HTTP 429, Groq HTTP 200 and a completed decision');

modelTable(slide('Comparison across approaches','Decision Rules F1 measures referral to human review.'),['XGBoost','TabTransformer','AgentK','DecisionRules','Autoencoder']);

const regimes = [['baseline','Baseline 29'],['intake','Cluster-free 28'],['no_amount','Without amount 27'],['temporal','Chronological 28']];
const ablation = slide('Feature ablation and time split','Earlier XGBoost experiments at the fixed model threshold.','submission/results/metrics.json');
table(ablation,['Input regime','F1','Average precision'],regimes.map(([key,label]) => {
  const row=ablations.find(r=>r.scenario===key && r.model==='XGBoost' && r.split==='test' && r.policy==='default');
  return [label,f(row?.f1),f(row?.ap)];
}),300);
text(ablation,'Removing the amount exposes how strongly this workbook separates the classes.',70,532,1140,56,26);

const timing = slide('CPU inference times','These timings come from the local held-out benchmark.');
table(timing,['Measurement','Time'],[['Full pipeline median',ms(test.end_to_end_p50_ms)],['Full pipeline p95',ms(test.end_to_end_p95_ms)],['XGBoost model p95',ms(model('XGBoost').latency_p95_ms)],['Agent K stage p95',ms(model('AgentK').latency_p95_ms)]],302);
text(timing,'A provider request adds network and generation time. The portal logs it separately.',70,527,1140,74,25);

await picture(slide('Agent K on a billing anomaly','The browser shows the tools and the evidence used for review.'),'browser_agent_k.png','Live Agent K workbench with rule findings and investigation tools');

lines(slide('Verification and limitations','Synthetic examples exercise the workflow.','Approch-1/evaluation/live_system_validation.json and seed_verification.json'),[
  `${live.passed} live checks covered ${live.scenario_results.length} varied inputs. All ${stress.successful_requests} requests completed with ${stress.concurrency_level} concurrent workers.`,
  'The 100 balanced examples have 100 paired synthetic billing PDFs. Some examples overlap training.',
  'On the held-out split, the local rules referred all 40 fraud cases and 145 legitimate cases.',
  'The measured scores describe this workbook. External clinical validation remains pending.',
],170,100);

lines(slide('Faculty demonstration','Start the portal and compare two claims.'),[
  'Run .\\submission\\START_DEMO.ps1 and open http://127.0.0.1:8001.',
  'Use the demo reviewer. With the -Production flag, create an account and sign in first.',
  'Read the model scores, XAI sensitivity, Agent K tools and decision log boxes.',
  'Discuss the Autoencoder result and why the decision rules refer too many cases.',
],170,100);

if (deck.slides.items.length !== 15) throw new Error('Expected exactly 15 slides');
const preview = path.join(build,'slides');
const delivery = path.join(build,'output');
await fs.mkdir(preview,{recursive:true});
await fs.mkdir(delivery,{recursive:true});
for (const [index,item] of deck.slides.items.entries()) {
  const png = await deck.export({slide:item,format:'png',scale:1});
  await fs.writeFile(path.join(preview,`slide-${String(index+1).padStart(2,'0')}.png`),new Uint8Array(await png.arrayBuffer()));
}
const candidate = path.join(build,'candidate.pptx');
await (await PresentationFile.exportPptx(deck)).save(candidate);
const output = path.join(delivery,'Presentation.pptx');
const receipt = path.join(build,'validation.json');
await fs.rm(output,{force:true});
await fs.rm(receipt,{force:true});
const tableSlides = [3,5,6,10,11,12];
const report = await finalizePresentation({
  workspaceDir:root, candidatePath:candidate, finalPath:output, pythonExecutable:python,
  integrityValidatorPath:path.join(skill,'container_tools/inspect_presentation_package_integrity.py'),
  layoutValidatorPath:path.join(skill,'container_tools/inspect_presentation_layout_geometry.py'),
  layoutArgs:['--expected-slide-size-emu','12192000,6858000','--validate-heading-fit',...tableSlides.flatMap(n=>['--require-native-table-slide',String(n)])],
  fontPolicy:{basis:'design',families:['Arial']},requiredNativeTableOwnerSlides:tableSlides,
  verifyArtifactToolImport:true,receiptPath:receipt,
});
console.log(JSON.stringify(report));
