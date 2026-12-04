import {measuredSensitivity} from '../lib/sensitivity'
import {formatFixed} from '../lib/format'

export function ModelSensitivity({data}:{data:unknown}){
  const result=measuredSensitivity(data)
  if(!result)return <section className="card" aria-label="Historical model sensitivity"><h3>Historical model sensitivity</h3>
    <p role="status">Complete, consistent replacement measurements are unavailable. No sensitivity chart is displayed.</p></section>
  return <section className="card" aria-label="Historical model sensitivity"><h3>Historical model sensitivity</h3>
    <p>All {result.rows.length} measured groups from {result.model_name}. Each change is the original score minus the score after replacing that field's encoded group with its training mean.</p>
    <p>Changes are in percentage points of the model score. They are non-additive sensitivity measurements, not SHAP, calibrated fraud risk or causal effects. A mean categorical vector may not describe a real person.</p>
    <p>Original score {formatFixed(result.score,6)} · all-fields baseline {formatFixed(result.baseline_score,6)} · non-additivity residual {formatFixed(result.interaction_residual,6)}.</p>
    <div style={{overflowX:'auto',maxWidth:'100%'}}><table aria-label="Complete training-mean sensitivity" style={{width:'100%',minWidth:560}}><thead><tr><th>Field group</th><th>Score change (pp)</th><th>Replacement score</th><th>Measured direction</th></tr></thead>
      <tbody>{result.rows.map(row=><tr key={row.feature}><td>{row.feature}</td><td>{row.impact_score>0?'+':''}{formatFixed(row.impact_score*100,3)} pp</td>
        <td>{formatFixed(row.replacement_score,6)}</td><td>{row.impact_score>0?'Raises model score':row.impact_score<0?'Lowers model score':'No measured change'}</td></tr>)}</tbody></table></div>
    <p>The separate cluster-free intake TreeSHAP explanation below has its own model and evidence provenance.</p>
  </section>
}
