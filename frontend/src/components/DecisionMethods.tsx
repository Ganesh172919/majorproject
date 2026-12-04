import {formatFixed} from '../lib/format'
export function DecisionMethods({data}:{data:any}){
  if(!data)return null
  const suite=data.dl_evaluations,models=suite?.models??{},agent=data.investigation
  return <section className="card" aria-label="Expanded method evidence"><h3>Expanded method evidence</h3>
    <p>These are the actual additional tools called for this submitted claim. Scores have different contracts; the anomaly score is excluded from the supervised DL mean.</p>
    <div style={{overflowX:'auto'}}><table aria-label="Measured deep-learning scores"><thead><tr><th>Model</th><th>Score</th><th>Meaning</th></tr></thead><tbody>
      {['MLP','ResidualMLP','CNN1D','TabTransformer','Autoencoder'].map(name=><tr key={name}><td>{name}</td>
        <td>{typeof models[name]?.probability==='number'?formatFixed(models[name].probability,4):'Unavailable'}</td>
        <td>{name==='Autoencoder'?'Normalized reconstruction error; not fraud probability':'Uncalibrated supervised model score'}</td></tr>)}
    </tbody></table></div>
    <p>Supervised DL mean: {typeof suite?.mean_dl_risk_pct==='number'?formatFixed(suite.mean_dl_risk_pct,1)+'%':'Unavailable'}. Missing checkpoints remain unavailable.</p>
    <p>Agent K: {agent?.agentic_verdict??'Unavailable'}. Its tool-derived recommendation is separate from a measured classifier and requires human source verification.</p>
    <details><summary>Intake model and Agent K tool evidence</summary><pre style={{whiteSpace:'pre-wrap',overflowWrap:'anywhere'}}>{JSON.stringify({intake:data.intake_evaluations,agent_k:agent},null,2)}</pre></details>
  </section>
}
