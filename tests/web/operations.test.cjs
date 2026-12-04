const {test} = require('node:test');
const assert = require('node:assert/strict');
const {readFileSync} = require('node:fs');
const vm = require('node:vm');
const source = readFileSync('Approch-1/webapp/static/operations.js', 'utf8');

function harness(fetcher) {
  class Element {
    constructor(id) { this.id=id; this.value=''; this.hidden=false; this.disabled=false; this.listeners={}; this.files=[]; this.children=[]; this.dataset={}; this.style={}; this.firstChild={textContent:id.replace('intel-','')}; this.classList={contains:()=>true}; }
    closest() { return this; }
    addEventListener(event, callback) { this.listeners[event]=callback; }
    toggleAttribute() {}
    replaceChildren(...children) { this.children=children; }
    append(...children) { this.children.push(...children); }
  }
  const nodes=new Map();
  const get=id=>{ if(!nodes.has(id))nodes.set(id,new Element(id)); return nodes.get(id); };
  const requests=[];
  const window={};
  const context={window,document:{getElementById:get,createElement:tag=>new Element(tag)},Node:Element,
    location:{search:''},URLSearchParams,Option:class {},FormData:class {append(){}},
    fetch:async(path,options)=>{requests.push({path,body:options?.body}); return fetcher(path,options);}};
  vm.runInNewContext(source,context);
  const valid={ClaimAmount:'1250',PatientIncome:'65000',PatientAge:'45',PatientGender:'F',PatientMaritalStatus:'Married',
    PatientEmploymentStatus:'Employed',ProviderSpecialty:'Cardiology',ClaimType:'Routine',ClaimSubmissionMethod:'Online',ClaimDate:'2024-03-15'};
  Object.entries(valid).forEach(([key,value])=>get('intel-'+key).value=value);
  const fire=(id,event='submit')=>get(id).listeners[event]({preventDefault(){}});
  return {get,fire,window,requests};
}
const response=data=>({ok:true,status:200,headers:{get:()=> 'application/json'},json:async()=>data});
const assessment={route:{route:'ROUTINE_REVIEW',priority:'P4',sla_hours:240,reasons:[]},probability:.1,threshold:.2,model:{calibration_served:'raw'},
  conformal:{available:false},expected_loss:125,investigation_cost:150,treeshap:{fields:[],base_log_odds:0,margin_log_odds:0,additivity_error:0},
  counterfactuals:[],rules:{ruleset:'study',version:'1',rule_risk_pct:5,fired:[]},policy_evidence:{query:'test',clauses:[]},
  explanation:{engine:'local',reviewer_summary:[],member_letter:'Study fixture only.'},telemetry:{total_latency_ms:1}};

test('empty empirical sets remain empty and request manual review',async()=>{
  const h=harness(()=>response({...assessment,conformal:{available:true,labels:[],empty:true,ambiguous:true,coverage_target:.9}}));
  await h.fire('intel-form');
  assert.equal(h.get('intel-conformal').textContent,'{}');
  assert.match(h.get('intel-conformal-detail').textContent,/empty set: manual review required/);
  assert.match(h.get('intel-conformal-detail').textContent,/no coverage guarantee/);
  assert.doesNotMatch(h.get('intel-conformal-detail').textContent,/both labels|filled with/);
});

test('score and cost proxy do not claim validated probabilities or savings',async()=>{
  const h=harness(()=>response({...assessment,bayes_review:true}));await h.fire('intel-form');
  assert.match(h.get('intel-prob-detail').textContent,/no externally validated fraud probability/);
  assert.match(h.get('intel-cost-detail').textContent,/Unvalidated score × amount proxy/);
  assert.match(h.get('intel-cost-detail').textContent,/does not establish expected loss or savings/);
  assert.doesNotMatch(h.get('intel-cost-detail').textContent,/reviewing is cheaper/);
});

test('blank numbers and fractional ages never reach inference',async()=>{
  const h=harness(()=>response(assessment));
  h.get('intel-ClaimAmount').value=''; await h.fire('intel-form');
  assert.equal(h.requests.length,0); assert.match(h.get('intel-status').textContent,/required/);
  h.get('intel-ClaimAmount').value='1250';h.get('intel-PatientAge').value='45.5';await h.fire('intel-form');
  assert.equal(h.requests.length,0);assert.match(h.get('intel-status').textContent,/whole number/);
});
test('changing claim invalidates the completed assessment and case action',async()=>{
  const h=harness(()=>response(assessment));await h.fire('intel-form');
  assert.equal(h.get('intel-results').hidden,false);assert.equal(h.get('intel-open-case').disabled,false);
  h.get('intel-ClaimAmount').value='999';await h.fire('intel-ClaimAmount','input');
  assert.equal(h.get('intel-results').hidden,true);assert.equal(h.get('intel-open-case').disabled,true);
  await h.fire('intel-case-form');assert.equal(h.requests.length,1);
});
test('failed assessment cannot open a case from a stale result',async()=>{
  let fail=false;const h=harness(()=>{if(fail)throw Error('Unavailable');return response(assessment);});
  await h.fire('intel-form');fail=true;await h.fire('intel-form');await h.fire('intel-case-form');
  assert.equal(h.requests.length,2);assert.equal(h.get('intel-results').hidden,true);assert.equal(h.get('intel-open-case').disabled,true);
});
test('late inference response cannot overwrite an edited claim',async()=>{
  let release;const h=harness(()=>new Promise(resolve=>release=resolve));const pending=h.fire('intel-form');
  h.get('intel-ClaimAmount').value='500';await h.fire('intel-ClaimAmount','input');release(response(assessment));await pending;
  assert.equal(h.get('intel-results').hidden,true);assert.equal(h.get('intel-open-case').disabled,true);
  assert.match(h.get('intel-status').textContent,/changed during assessment/);
});
test('late document response is discarded after claim changes',async()=>{
  let release;const h=harness(()=>new Promise(resolve=>release=resolve));h.get('intel-file').files=[{size:10}];
  const pending=h.fire('intel-analyze-doc','click');await h.fire('intel-ClaimAmount','input');
  release(response({facts:{doc_duplicate:true}}));await pending;
  assert.equal(h.get('intel-doc-result').hidden,true);assert.match(h.get('intel-doc-status').textContent,/changed during analysis/);
});
test('a failed research fetch is retried on the next workspace visit',async()=>{
  let attempts=0;const audit={shortcut_audit:{finding:'Fixture',tree:'Fixture'},cross_validation:{design:{folds:25,confidence_interval:'fixture'},summary:[]},
    figure_urls:[],holdout:{conformal:{levels:[]},fairness:{}},generated_utc:'fixture',script:'fixture'};
  const h=harness(path=>{
    if(path==='/api/research/audit'){if(++attempts===1)throw Error('Temporary failure');return response(audit);}
    if(path==='/api/rules/backtest')return response({note:'fixture',test_split:{rules:[]}});
    if(path==='/api/governance/registry')return response({models:[]});
    return response({status:'insufficient_data',message:'fixture',features:[]});
  });
  h.window.prepareOperationsWorkspace('research');await new Promise(setImmediate);
  h.window.prepareOperationsWorkspace('research');await new Promise(setImmediate);
  assert.equal(attempts,2);assert.match(h.get('research-status').textContent,/Audit generated/);
  const template=readFileSync('Approch-1/webapp/templates/operations.html','utf8');
  assert.match(template,/Current Claim Intelligence preserves empty sets/);
  assert.match(template,/do not measure insurer savings/);
});
