// Update the existing editable defense deck from verified aggregate evidence.
// Uses the bundled Artifact Tool; preserves the original cover and visual theme.
import fs from 'node:fs/promises';
import path from 'node:path';
import {createHash} from 'node:crypto';
import {fileURLToPath,pathToFileURL} from 'node:url';
const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'../..');
const modules=process.env.RUNTIME_NODE_MODULES;
const skill=process.env.PRESENTATION_SKILL_DIR;
const python=process.env.RUNTIME_PYTHON;
if(!modules||!skill||!python) throw Error('Set bundled runtime and presentation skill paths.');
const {FileBlob,PresentationFile}=await import(pathToFileURL(path.join(modules,'@oai/artifact-tool/dist/artifact_tool.mjs')).href);
const {finalizePresentation,makeSpeakerNotesParagraphs}=await import(pathToFileURL(path.join(skill,'container_tools/artifact_tool_utils.mjs')).href);
const source=path.resolve(process.argv[2]||path.join(root,'submission/deliverables/Defense_Presentation.pptx'));
const build=path.join(root,'.build/submission-refresh/defense-'+Date.now());
await fs.mkdir(build,{recursive:true});
await fs.mkdir(path.join(build,'output'),{recursive:true});
const deck=await PresentationFile.importPptx(await FileBlob.load(source));
const inventory=(await deck.inspect({select:'$.slides[*]',include:['id','index','elements.id','elements.kind','elements.name','elements.text','elements.position']})).records;
if(inventory.length!==18) throw Error('Expected the existing 18-slide defense deck.');
const read=async n=>JSON.parse(await fs.readFile(path.join(root,'submission/results',n+'.json'),'utf8'));
const replay=await read('workbook_replay_current');
const modern=await read('modern_baseline');
const research=await read('research_verification');
const documents=await read('document_verification');
const capacity=await read('capacity_final');
const major=await read('major_agent_evaluation');
const publication=await read('publication_study');
const publicationCheck=await read('publication_study_verification');
if(publicationCheck.status!=='passed'||publicationCheck.result_sha256!==createHash('sha256').update(await fs.readFile(path.join(root,'submission/results/publication_study.json'))).digest('hex'))throw Error('Verified publication study required.');
if(major.status!=='passed'||major.cohort.cases!==675)throw Error('Major-agent study required.');
const loginMisses=3-capacity.target_outcomes.login_repetitions_meeting_target;
const india=JSON.parse(await fs.readFile(path.join(root,'Approch-1/research/india_v1/results/research.json'),'utf8'));
if(modern.status!=='completed'||research.status!=='passed') throw Error('Verified experiments required.');
const metrics=(await read('metrics')).filter(r=>r.split==='test'&&r.policy==='validation_f1');
const model=n=>replay.metrics.find(r=>r.model===n);
const display=n=>({GradientBoosting:'HistGB',LogisticRegression:'Logistic Reg.',TabTransformer:'TabTransf.'}[n]||n);
const f=v=>Number(v).toFixed(4);
const ink='#122447',muted='#445977',teal='#009D8F';
const slide=n=>deck.slides.items[n-1];
const authoredNames=new Set(['Subtitle','Selection evidence','Interpretation','Recall interval','TabM protocol','Retained failure','Paired uncertainty scope','Integrity limits']);
for(const r of inventory.slice(1))for(const e of r.elements)if(authoredNames.has(e.name))deck.delete(e.id);
const element=(n,name)=>{const e=inventory[n-1].elements.find(e=>e.name===name);if(!e) throw Error(`${n}: ${name}`);return deck.resolve(e.id);};
function text(n,name,value,size='14.5pt'){
 const box=element(n,name);box.text=value;box.text.style={typeface:'Calibri',fontSize:size,color:ink,bold:false};return box;
}
function addText(n,name,value,position,size='14.5pt',color=ink,bold=false){
 const box=slide(n).shapes.add({name,geometry:'textbox',position,fill:'none',line:{fill:'none',width:0}});
 box.text=value;box.text.style={typeface:'Calibri',fontSize:size,color,bold};return box;
}
function title(n,head,sub,label){
 const box=text(n,'TextBox 2',head,'23pt');box.position={left:52.8,top:23.04,width:925,height:39};
 addText(n,'Subtitle',sub,{left:52.8,top:65,width:1165,height:32},'12.5pt',muted);
 const e=inventory[n-1].elements.find(e=>e.name==='Rounded Rectangle 3');
 if(e){const b=deck.resolve(e.id);b.text=label;b.text.style={typeface:'Calibri',fontSize:'11pt',color:'#FFFFFF',bold:true};}
 text(n,'TextBox 5','IIIT Dharwad | J. Ganesh · B. Varshith · M. Jagadeshwar | Adviser: Prof. Ramesh Athe','9pt');
 text(n,'TextBox 6',`${n} / 18`,'9.5pt');
 // The original full-width separator is redundant with the existing top stripe.
 const rule=inventory[n-1].elements.find(e=>e.name==='Rectangle 4');
 if(rule)deck.delete(rule.id);
}
function remove(n,kind){for(const e of inventory[n-1].elements)if(e.kind===kind)deck.delete(e.id);}
function table(n,headers,rows,position,size='12pt'){
 const values=[headers,...rows];
 const t=slide(n).tables.add({name:'Verified results',rows:values.length,columns:headers.length,...position,values});
 t.borders.assign({style:'solid',fill:'#CBD4DF',width:1});
 for(let r=0;r<values.length;r++)for(let c=0;c<headers.length;c++){
  const cell=t.getCell(r,c);cell.fill=r===0?ink:r%2?'#F1F5F9':'#FFFFFF';
  cell.text.style={typeface:'Calibri',fontSize:size,color:r===0?'#FFFFFF':ink,bold:r===0};
 }
 return t;
}
async function figure(n,name,position){
 const folder=name==='system_architecture_slide.png'?'submission/figures':'Approch-1/paper/figures';
 const blob=await fs.readFile(path.join(root,folder,name));
 slide(n).images.add({blob,contentType:'image/png',alt:'Verified checkpoint evidence: '+name,fit:'contain',position});
}
function notes(n,cues,sources=[]){slide(n).speakerNotes.text=makeSpeakerNotesParagraphs({cues,sources:[...sources,'submission/results/research_verification.json','submission/results/workbook_replay_current.json','submission/results/modern_baseline.json','submission/results/modern_verification.json']});}

// Preserve cover geometry and typography while correcting two legacy labels.
element(1,'Rounded Rectangle 5').text.replace('4-Stage Agentic AI','Local tool workflow');
element(1,'Rounded Rectangle 6').text.replace('Respan and Parallel','Local / optional cloud');
for(const e of inventory[0].elements)if(e.kind==='shape'&&e.text&&/Mini Project/i.test(e.text))deck.resolve(e.id).text.replace(/Mini Project/gi,'Major Project');
for(const e of inventory[0].elements)if(typeof e.text==='string'&&e.text.includes('A local research platform comparing classical ML, PyTorch, Agent K and structured decision support'))deck.resolve(e.id).text.replace('A local research platform comparing classical ML, PyTorch, Agent K and structured decision support','Major Project: verified evidence agents, explainable ML, PyTorch and structured decision support');
// Body edits correct unsupported and stale claims.
title(2,'Research Problem and Evidence Boundaries','A rare-label internal benchmark with explicit limits','CONTEXT');
text(2,'TextBox 9','Research constraints\n\n• 270 of 4,500 claims carry fraud labels (6%). Always predicting legitimate gives 94% accuracy and zero fraud recall.\n\n• Exclude post-adjudication ClaimStatus, outcome labels and identifiers from model inputs.\n\n• Cluster provenance is unknown. Intake removes it; chronological testing keeps whole dates together.\n\n• A post-hoc depth-two amount/income rule matches all 4,500 labels. This in-sample shortcut limits research claims; it does not prove how labels were generated.');
remove(2,'image');await figure(2,'verified_intake_pr.png',{left:679,top:190,width:536,height:385});
text(2,'TextBox 12','Intake PR curves from frozen checkpoint scores; test N = 675','11pt');
notes(2,['Do not infer financial savings or compliance certification from internal classification scores.','The historical test partitions have been reviewed previously.']);

title(3,'Architecture and Service Boundaries','Independent ML, neural and agentic runtimes with a review workflow','ARCHITECTURE');
remove(3,'image');await figure(3,'system_architecture_slide.png',{left:74,top:133,width:1134,height:274});
text(3,'TextBox 9','29-feature historical contract; 28-feature intake excludes Cluster. No outcome fields or identifiers.','11pt');
text(3,'TextBox 12','Approach 1: classical ML\n\nSix original estimators.\nLegacy XGBoost F1 0.9877 on 675 internal test rows.','13pt');
text(3,'TextBox 15','Approach 2: neural ML\n\nFive original networks plus six new TabM checkpoints.\nSeparate training protocols.','13pt');
text(3,'TextBox 18','Approach 3: evidence agent\n\nBounded planner and real model tools.\nLegacy Agent K and rule chain retained separately.','13pt');
text(3,'TextBox 21','Decision support\n\nTyped provider evidence and local rule fallback.\nHuman review remains required.','13pt');
notes(3,['Preserve microservice boundaries. The modern experiment does not replace deployed RandomForest.']);

title(4,'Dataset, Partitions and Feature Contract','4,500 source rows; no external provenance claim','DATA CONTRACT');
text(4,'TextBox 9','Reproducible data contract\n\n• Random split: train 3,150 (189 positive), validation 675 (41), test 675 (40).\n\n• Historical baseline: seven numeric and 22 one-hot columns = 29 features from eleven raw fields.\n\n• Intake: 28 features without Cluster. No-amount: 27 without Cluster or ClaimAmount.\n\n• Chronological intake: 3,152 train, 677 validation and 671 test; whole-date boundaries.\n\n• Preprocessors fit training rows only. Origin, currency and label adjudication are undocumented. Hash identity does not authenticate clinical truth.');
remove(4,'image');await figure(4,'verified_regime_f1.png',{left:655,top:181,width:560,height:390});
text(4,'TextBox 12','Four internal regimes at validation-selected thresholds','11pt');
notes(4,['A hash confirms file identity, not clinical truth.','No ClaimStatus, ClaimLegitimacy, ClaimID, PatientID or ProviderID reaches consumed feature vectors.']);

title(5,'Classical Models and Operating Policies','Original deployed checkpoints and shared regime models are distinct','APPROACH 1');
text(5,'TextBox 9','Linear and margin baselines\n\n• Logistic Regression: regularized linear model; legacy replay TP 40, FP 24.\n\n• RBF SVM: nonlinear margin; legacy F1 0.9114. A sigmoid of a margin is not fitted Platt calibration.');
text(5,'TextBox 12','Tree comparators\n\n• Legacy RandomForest: TP 39, FP 0, FN 1.\n\n• Legacy XGBoost and histogram boosting: TP 40, FP 1, FN 0.\n\n• Shared-regime thresholds maximize validation F1. The selected intake model uses validation AP, then F1 and declared model order.');
remove(5,'image');addText(5,'Selection evidence','Validation-selected intake model\n\nRandomForest threshold 0.416667\nTest precision 1.0000; recall 0.9750\nF1 0.9873; AP 1.0000\n\nThese are internal retrospective results.',{left:685,top:245,width:500,height:330},'18pt');
text(5,'TextBox 15','Selection and threshold are determined from validation labels','11pt');
notes(5,['Do not describe class weighting as calibration.','Do not combine metrics from original and shared checkpoint families.']);

title(6,'Original Classical Checkpoint Replay','675 test rows, 40 positive labels; original operating points','CLASSICAL RESULTS');
remove(6,'table');remove(6,'image');
table(6,['Model','Precision','Recall','F1','AP'],['XGBoost','GradientBoosting','RandomForest','SVM','DenseMLP','LogisticRegression'].map(n=>{const r=model(n);return[display(n),...['precision','recall','f1','pr_auc'].map(k=>f(r[k]))];}),{left:53,top:125,width:653,height:330},'12pt');
addText(6,'Interpretation','Replay matches the archived metrics and checkpoint hashes.\n\nThe shared 32-model experiment and supplementary 5 × 5 CV use separate configurations and operating policies.',{left:66,top:487,width:625,height:150},'16pt');
await figure(6,'verified_intake_pr.png',{left:737,top:180,width:478,height:390});
text(6,'TextBox 11','Shared intake ranking curves; distinct checkpoint family','10.5pt');
notes(6,['AP is stepwise average precision, not trapezoidal PR area.','The supplementary 425 in-memory fits are separate from the original checkpoints.']);

title(7,'Thresholds, Errors and Uncertainty','Perfect ranking can coexist with a missed fraud label','UNCERTAINTY');
remove(7,'image');remove(7,'table');
table(7,['Selected intake RF','Predicted legitimate','Predicted fraud'],[['Actual legitimate','635','0'],['Actual fraud','1','39']],{left:70,top:181,width:545,height:180},'13pt');
addText(7,'Recall interval','Recall: 39 / 40 = 0.9750\nExact 95% interval: [0.8684, 0.9994]\n\nAP = 1.0000 at this score ranking.\nThe validation threshold still misses one positive.',{left:80,top:390,width:520,height:210},'18pt');
await figure(7,'verified_intake_pr.png',{left:663,top:173,width:552,height:400});
text(7,'TextBox 9','Confusion matrix at validation threshold 0.416667','11pt');
text(7,'TextBox 12','Scores are not certified calibrated probabilities','11pt');
notes(7,['The interval is Clopper-Pearson for recall with 40 positive observations.','Ranking metrics do not choose an operating threshold or certify calibration.']);

title(8,'Neural Models and the Modern Supplement','Five original networks plus an official TabM comparator','APPROACH 2');
text(8,'TextBox 9','Original neural architectures\n\n• MLP and ResidualMLP learn dense feature interactions.\n\n• CNN1D assumes ordered-column locality; clinical spatial meaning is unestablished.\n\n• The compact attention comparator is not an exact published TabTransformer reproduction.\n\n• Autoencoder reconstructs legitimate inputs. It finds 1 of 40 positive labels at its saved threshold: F1 0.0299, AP 0.0523.\n\n• Checkpoint, split and threshold policy accompany every result.');
remove(8,'image');addText(8,'TabM protocol','Official TabM 0.0.3\n\n2 blocks × width 128; 16 members\nDropout 0.1; AdamW learning rate 0.002\nTrain-only numerical bins and embeddings\nNative categorical indices\nSeeds 42, 43, 44; intake and temporal\nValidation AP checkpoint selection\nValidation F1 thresholds\n\nFixed CPU configuration; no full benchmark search.',{left:686,top:177,width:510,height:420},'18pt');
text(8,'TextBox 12','Official implementation: github.com/yandex-research/tabm','11pt');
notes(8,['TabM (ICLR 2025) is a modern baseline; the measured configuration does not reproduce its full benchmark.'],['https://arxiv.org/abs/2410.24210','https://github.com/yandex-research/tabm']);

title(9,'Original Neural Checkpoint Replay','All five neural models replayed on the same 675 test rows','NEURAL RESULTS');
remove(9,'table');remove(9,'image');
table(9,['Model','Precision','Recall','F1','AP'],['MLP','ResidualMLP','CNN1D','TabTransformer','Autoencoder'].map(n=>{const r=model(n);return[display(n),...['precision','recall','f1','pr_auc'].map(k=>f(r[k]))];}),{left:53,top:125,width:624,height:400},'13pt');
addText(9,'Retained failure','Retained negative result\n\nAutoencoder: TP 1, FP 26, FN 39\n\nAnomaly reconstruction error is weakly aligned with this fraud label.\n\nNo post-hoc replacement or hidden exclusion improves this comparison.',{left:736,top:210,width:455,height:350},'19pt');
text(9,'TextBox 10','Saved operating points; distinct from the shared-regime networks','11pt');
notes(9,['The DenseMLP scikit-learn reference is separate from the PyTorch MLP.','Old latency figures were batch-amortized and are removed from this interactive comparison.']);

title(10,'Ablations and Chronological Evaluation','Validation-selected thresholds; same source and retrospective test reuse','FOUR REGIMES');
remove(10,'table');remove(10,'image');
table(10,['Model','Baseline F1','Intake F1','No amount F1','Temporal F1'],['RandomForest','XGBoost','GradientBoosting','MLP','ResidualMLP','CNN1D'].map(n=>[display(n),...['baseline','intake','no_amount','temporal'].map(s=>f(metrics.find(r=>r.scenario===s&&r.model===n).f1))]),{left:53,top:125,width:595,height:322},'11.5pt');
text(10,'TextBox 10','Interpretation\n\nRemoving ClaimAmount weakens every family. This is predictive dependence, not causality.\n\nLater dates from this workbook do not establish external transfer.');
await figure(10,'verified_regime_f1.png',{left:679,top:181,width:536,height:390});
text(10,'TextBox 13','Reproduced results from 32 frozen checkpoints','11pt');
notes(10,['All 128 metric rows reproduce.','Temporal test has 671 cases and 37 fraud labels, not the random split counts.']);

title(11,'Bounded Evidence Investigator','A separate authenticated planner with actual model tools','MAJOR EXTENSION');
text(11,'TextBox 9','1: obtain model evidence\n\nStrict ten-field intake; authenticated portal request. Bind claim, checkpoint, preprocessor and audit hashes.','17pt');
text(11,'TextBox 12','2: verify and reflect\n\nCheck scores, raw-margin TreeSHAP, empirical sets and local rule references. Select rechecks for uncertain or flagged cases.','17pt');
text(11,'TextBox 15','3: recheck model sensitivity\n\nAt most three model-tool calls. Rescore displayed numerical candidates; retain failed optional rechecks as partial/manual.','17pt');
text(11,'TextBox 18','4: publish review evidence\n\nStructured rationale references and canonical content digest. Browser verifies before display; all routes require human review.','17pt');
notes(11,['Deterministic planner, not an LLM ReAct reproduction. Legacy Agent K and independent chain remain available.','Twelve-second elapsed admission budget and five-second socket-I/O timeout are not a hard real-time guarantee against hostile slow streaming.','Authentication revocation or lineage changes abort; unavailable critical evidence yields no score.'],['Approach-3-Agentic-AI/app/services/evidence_agent.py','docs/records/evaluations/2026-12-major-agent-study.md']);

title(12,'TabM: Three Seeds and Predeclared Ensemble','Six checkpoints, train-only embeddings and validation-only thresholds','MODERN RESULTS');
text(12,'TextBox 9','Measured modern comparison\n\n• Official TabM 0.0.3 and numerical embeddings 0.0.12.\n\n• Seeds 42, 43, 44 were declared before test evaluation.\n\n• Average sigmoid probabilities within each model, then mean the three seeds.\n\n• The ensemble threshold is selected on its validation probabilities.\n\n• Intake N=675; temporal N=671. No test-selected best seed.','17pt');
remove(12,'table');
table(12,['Regime','Seed','F1','AP'],modern.results.flatMap(r=>[...r.seed_results.map(s=>[r.scenario,String(s.seed),f(s.test.f1),f(s.test.ap)]),[r.scenario,'Mean',f(r.seed_ensemble.test.f1),f(r.seed_ensemble.test.ap)]]),{left:595,top:125,width:632,height:533},'13pt');
notes(12,['The arithmetic mean is predeclared, not chosen because it wins.','Intake ensemble TP40 FP3 FN0; temporal TP36 FP0 FN1.'],['https://github.com/yandex-research/tabm']);

title(13,'Typed Decision Support and Provenance','Archived provider checks are separated from current offline verification','APPROACH 4');
text(13,'TextBox 9','Decision Studio\n\n• Typed evidence aggregates model scores and screening counts.\n\n• Configured providers or deterministic local fallback can produce review recommendations.\n\n• Earlier HTTP 200/429 outcomes are archived telemetry. No provider was contacted for the current verification.\n\n• Self-reported provider confidence is not a calibrated clinical probability.');
text(13,'TextBox 12','Review and audit\n\n• Keep model, provider, status and elapsed-time provenance.\n\n• Authenticated local history and dossier views support review.\n\n• User databases, credentials and row-level source derivatives stay outside the shareable archive.\n\n• A recommendation requires human assessment and does not adjudicate fraud.');
notes(13,['No claim of current cloud availability or compliance certification.','Current API and browser tests use offline fallback.']);

title(14,'Matched Policies and Evidence Integrity','Same model and claims reveal review workload and verifier blind spots','AGENT RESEARCH');
text(14,'TextBox 9',`675 test cases, 40 source positives\n\nAll eight policies recover those labels.\n675 agent packets and 275 rechecks match the frozen model.\nNo external accuracy established.`,'16pt');
remove(14,'table');remove(14,'image');
const policyLabels=[['model_only','Model only'],['full','Full policy'],['without_cost_proxy','No cost proxy'],['without_rules','No rules'],['without_uncertainty','No uncertainty']];
table(14,['Policy','Referred','Legit. FP','F1'],policyLabels.map(([key,label])=>{const r=publication.analysis.cohorts.test.policies[key];return[label,String(r.referrals),String(r.matrix[0][1]),f(r.f1)];}),{left:53,top:352,width:576,height:305},'12.5pt');
table(14,['Fault family','Eligible','Full agent'],[['9 inconsistent','216','Reject 216'],['3 coherent','72','Accept 72'],['Timeout','17','Partial 17'],['Lineage change','17','Reject 17'],['False crossing','17','Partial 17']],{left:660,top:173,width:556,height:330},'12.5pt');
addText(14,'Integrity limits','Balanced attribution, same-ID clause text and coherent score forgery pass every checker.\n\nOnly 17 cases execute optional rechecks.',{left:682,top:519,width:508,height:100},'14pt');
text(14,'TextBox 13','Full policy: 256 / 675 referrals. All handoffs require review','10.5pt');
notes(14,['Eight fixed policies use identical evidence on 675 validation and 675 reused test cases. The full policy adds 215 legitimate-labelled test referrals versus model-only without another positive label. Removing rules changes 157, removing uncertainty changes 41, and removing cost proxy changes zero. Overlapping effects are not additive.','Two thousand paired class-stratified bootstraps use seed 20261204 and condition on fixed labels/models. This retrospective protocol cannot undo prior test inspection. No deployment gate was changed.','Fifteen designed fault families reuse 24 balanced cases. Nine single-invariant families yield 216 rejects. Three coherent families yield 72 accepted corruptions under both checked approaches. All 48 clean controls per checker pass. Seventeen cases plan optional tools. Other checkers do not execute those tools and get no defence credit.','The earlier legacy combined referral F1 is 0.3089 under different inputs and routing. It is supporting context rather than a matched ablation.'],['submission/results/publication_study.json','submission/results/publication_study_verification.json','docs/records/plans/2026-12-publication-evaluation.md','submission/results/major_agent_evaluation.json']);

title(15,'Modern Comparison and Paired Uncertainty','TabM does not improve the observed RandomForest F1','PAIRED COMPARISON');
remove(15,'image');remove(15,'table');
for(const e of inventory[14].elements)if(e.kind==='shape'&&e.name.startsWith('Rounded Rectangle'))deck.delete(e.id);
table(15,['Regime','RF F1','TabM F1','Difference','95% interval'],modern.results.map(r=>{const a=r.seed_ensemble.test.f1,b=r.reference_random_forest.f1,ci=r.paired_ensemble_minus_reference.intervals.delta_f1;return[r.scenario,f(b),f(a),f(a-b),`[${f(ci[0])}, ${f(ci[1])}]`];}),{left:70,top:180,width:1140,height:200},'16pt');
addText(15,'Paired uncertainty scope','1,000 paired stratified bootstrap replicates; seed 20261201\n\nConditional on observed classes, fixed trained models and validation thresholds.\nRetraining, future shifts and external-domain uncertainty are excluded.\n\nBrier / ECE: intake 0.00790 / 0.01213; temporal 0.00348 / 0.00587.\nThese are diagnostics, not certification of calibration.',{left:94,top:410,width:1090,height:217},'18pt');
text(15,'TextBox 9','A fixed CPU experiment does not establish state-of-the-art superiority','11pt');
text(15,'TextBox 12','TabPFN and external insurer cohorts remain unmeasured','11pt');
notes(15,['The intake interval includes zero. The temporal interval ends at zero. Neither establishes superiority.','TabPFN is related work, not an executed baseline.'],['https://arxiv.org/abs/2410.24210','https://doi.org/10.1038/s41586-024-08328-6']);

title(16,'Local Launch and India Interface','English presentation with an explicit INR boundary','LOCAL DEMO');
text(16,'TextBox 9',`Portable laboratory\n\npython submission/scripts/serve.py\nOpen http://127.0.0.1:8080\n\n• Saved models and fabricated example inputs.\n\n• Runs without the private workbook or account ledger.\n\n• Current paper: ${documents.pdf_pages} PDF pages; Word companion: ${documents.word_rendered_pages} pages.\n\n• Current project report and 18-slide defense are synchronized.`,'17pt');
text(16,'TextBox 12',`Full local platform\n\n.\\submission\\START_PLATFORM.ps1\nOpen http://127.0.0.1:3000\n\n• Launcher supervises the services. Gateway serves the SPA and proxies requests.\n\n• English, INR and IST presentation. Source currency remains unverified.\n\n• Initial scripts: ${(capacity.browser.initial_js_gzip_bytes/1024).toFixed(1)} KiB gzip. Fonts: ${(capacity.browser.font_download_bytes/1024).toFixed(1)} KiB.\n\n• Privacy notice remains draft. Full portal research needs authorized private inputs.`,'17pt');
notes(16,['Check port ownership before starting services. Do not stop unrelated applications.','submission/SUBMISSION_GUIDE.md gives environment and dependency commands.']);

title(17,'Verification and Release Evidence','Current local checks; historical training runtime remains separately recorded','VERIFICATION');
remove(17,'table');
table(17,['Check','Verified scope','Result'],[
 ['Shared checkpoint audit','32 checkpoints; 128 metric rows','PASS'],
 ['Modern TabM replay','6 checkpoints; 16 validation/test rows','PASS'],
 ['End-to-end suite','173 passed; zero failed or skipped','PASS'],
 ['Nine-tab Chrome check','Zero console errors; six APIs HTTP 200','PASS'],
 ['Builds and documentation','Frontend + gateway; freshness + coverage','PASS'],
 ['Protected document integrity','All 148 task-start hashes preserved','PASS'],
 ['Final capacity hold','100 users, 1000 fixture accounts, local mix','PASS under explicit test admission'],
 ['50 simultaneous portal logins',`150 HTTP 200; ${loginMisses}/3 latency misses`,`${loginMisses?'MISS':'PASS'}: worst ${(capacity.login_burst.p95_ms/1000).toFixed(2)} s`],
 ['AI / privacy controls','792 scores, 675 agent cases, 8 TLS','PASS / notice draft'],
 ['Publication study','1,350 cases, 15 fault families, 9 unit tests','Reproduced / blind spots retained'],
 ['Portable release','No recognized secrets; clean extraction replay','PASS'],
],{left:53,top:125,width:1174,height:533},'12.5pt');
notes(17,['The scanner recognizes configured patterns and private paths; this is not a general security certification.','Current Python3.15 replay does not relabel historical Python3.12 training.','The AI parity audit uses 24 existing balanced heldout cases and independently computed frozen-checkpoint scores. It tests software behavior, not clinical accuracy. Eighteen AI reliability tests reject corrupt model evidence with HTTP 503 and no score. The autoencoder UI distinguishes normalized score from raw reconstruction MSE and the fitted threshold. 24 mounted intake-intelligence cases match checkpoint/calibration and raw TreeSHAP arithmetic. 48 two-decimal grids match, including all 32 displayed crossings. Eight further uncertainty tests and eight operations-script tests pass. The retrospective 675-case diagnostic preserves 64 empty and 611 singleton sets, with 611 true-label inclusions (90.52%). Empty sets require manual review; reused validation supplies no coverage guarantee. Historical filled-set tables remain separate. Score-weighted amounts are unvalidated cost proxies. Grid minimality is not global continuous minimality or clinical validity.','Eight strict HTTPS checks used existing public CPython fixtures, client-local CA trust and a disposable ledger. TLS 1.3, Secure cookies, negative trust/hostname controls and erasure passed. No certificate generation, key copying or OS/browser trust changes; deployment certificates remain unverified.'],['tests/e2e/test_results.json','submission/results/ai_functionality_check.json','submission/results/claim_intelligence_check.json','submission/results/security_audit.json','submission/results/browser_submission_check.json','submission/results/portable_package_check.json','submission/results/tls_transport_check.json']);

title(18,'Conclusions and Next Research Stage','Strong internal evidence with explicit limits on external claims','CONCLUSION');
text(18,'TextBox 9','Measured conclusions\n\n• Selected intake RandomForest: TP39 FP0 FN1, F1 0.9873, AP 1.0000.\n\n• Official TabM ensemble: intake F1 0.9639; temporal F1 0.9863. No observed F1 improvement over RandomForest.\n\n• Autoencoder failure and review false positives remain visible.\n\n• A post-hoc two-field rule fits every workbook label. High internal scores can reflect this shortcut.','18pt');
text(18,'TextBox 12',`India research and next validation\n\n• Six paired 83x scale fits: maximum score difference ${Math.max(...india.paired_training.rows.map(r=>r.maximum_probability_delta)).toExponential(2)}.\n\n• 23 official public observations; zero labelled individual claims. No generated patient records.\n\n• Same 50 synthetic cases: kappa 0.7882 at factor 83; 0.1601 at GDP PPP 20.452242.\n\n• PPP amount / income extrapolation: 46/50 and 31/50. This does not validate PPP or fraud accuracy.`,'17pt');
notes(18,['Do not claim state-of-the-art superiority, clinical approval, measured savings or external generalization.','The paired India fits use one seed and a previously inspected test partition. They never replace the frozen services.','TabICLv2, TabPFN-3.5 and the 1 December 2026 TabPFN-4 announcement are unmeasured related work.',`All150 current logins succeed; ${loginMisses}/3 miss the proposed five-second p95. Earlier series each had two misses and remain visible. No causal explanation or production readiness is claimed. Privacy notice remains draft. Major-agent evidence verification is distinct from real-world fraud accuracy.`],['submission/results/major_agent_evaluation.json','submission/results/capacity_final.json']);

// All authored text uses explicit whole or half point sizes. The source cover
// remains unchanged and its typography is checked against the original.
const candidate=path.join(build,'candidate.pptx');
await (await PresentationFile.exportPptx(deck)).save(candidate);
const result=await finalizePresentation({workspaceDir:build,candidatePath:candidate,finalPath:path.join(build,'output/Defense_Presentation.pptx'),
 pythonExecutable:python,integrityValidatorPath:path.join(skill,'container_tools/inspect_presentation_package_integrity.py'),
 layoutValidatorPath:path.join(skill,'container_tools/inspect_presentation_layout_geometry.py'),
 layoutArgs:['--expected-slide-size-emu','12191695,6858000','--expected-slide-count','18','--cover-role','preserve','--validate-bullet-geometry',...[6,7,9,10,12,14,15,17].flatMap(n=>['--require-native-table-slide',String(n)])],
 sourcePresentationPath:source,sourceTemplatePath:source,
 requiredNativeTableOwnerSlides:[6,7,9,10,12,14,15,17],
 fontPolicy:{basis:'reference',families:['Calibri'],referencePath:source,referenceSha256:createHash('sha256').update(await fs.readFile(source)).digest('hex')},
 verifyArtifactToolImport:true,receiptPath:path.join(build,'validation.json')});
console.log(JSON.stringify({build,result}));
