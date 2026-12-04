export type SensitivityRow={feature:string;impact_score:number;replacement_score:number}
export type Sensitivity={score:number;baseline_score:number;interaction_residual:number;model_name:string;rows:SensitivityRow[]}
const finite=(value:unknown):value is number=>typeof value==='number'&&Number.isFinite(value)
const historicalGroups=new Set(['ClaimAmount','PatientAge','PatientIncome','ClaimYear','ClaimMonth','ClaimDayOfWeek','Cluster',
  'PatientGender','ProviderSpecialty','PatientMaritalStatus','PatientEmploymentStatus','ClaimType','ClaimSubmissionMethod'])
/** Validate measured score differences; these are independent replacements, not additive SHAP. */
export function measuredSensitivity(value:any):Sensitivity|null{
  if(value?.method!=='grouped_training_mean_replacement'||value.is_additive!==false||value.is_causal!==false
    ||!finite(value.score)||value.score<0||value.score>1||!finite(value.baseline_score)||value.baseline_score<0||value.baseline_score>1
    ||!finite(value.interaction_residual)||!Array.isArray(value.all_attributions)||value.all_attributions.length!==historicalGroups.size)return null
  const names=new Set<string>(),rows:SensitivityRow[]=[]
  for(const row of value.all_attributions){
    if(typeof row?.feature!=='string'||!historicalGroups.has(row.feature)||names.has(row.feature)
      ||!finite(row.impact_score)||Math.abs(row.impact_score)>1||!finite(row.replacement_score)||row.replacement_score<0||row.replacement_score>1
      ||Math.abs(value.score-row.replacement_score-row.impact_score)>1.5e-6+1e-12)return null
    names.add(row.feature);rows.push({feature:row.feature,impact_score:row.impact_score,replacement_score:row.replacement_score})
  }
  // Each source quantity is rounded to six decimals. Sum tolerances grow with
  // the number of groups; they do not alter any classifier/routing threshold.
  const residual=value.score-value.baseline_score-rows.reduce((sum,row)=>sum+row.impact_score,0)
  if(Math.abs(residual-value.interaction_residual)>(rows.length+3)*.5e-6+1e-12)return null
  return {score:value.score,baseline_score:value.baseline_score,interaction_residual:value.interaction_residual,
    model_name:typeof value.model_name==='string'?value.model_name:'Reported classifier',rows}
}
