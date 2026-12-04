export function validatedPublicationStudy(value: any): any | null {
  if(value?.status!=='completed_with_limitations')return null
  const names=['model_only','high_rules_only','model_or_high_rule','model_or_uncertainty','full','without_cost_proxy','without_rules','without_uncertainty']
  for(const [cohort,positives] of [['validation',41],['test',40]] as const){
    const data=value.analysis?.cohorts?.[cohort]
    if(data?.cases!==675||data.source_positives!==positives)return null
    for(const name of names){
      const row=data.policies?.[name],m=row?.matrix
      if(!Array.isArray(m)||m.length!==2||m.some((r:any)=>!Array.isArray(r)||r.length!==2))return null
      const [[tn,fp],[fn,tp]]=m
      if(![tn,fp,fn,tp].every(n=>Number.isInteger(n)&&n>=0)||tn+fp+fn+tp!==675||tp+fn!==positives)return null
      if(row.referrals!==tp+fp||!Number.isFinite(row.f1)||Math.abs(row.f1-(2*tp/(2*tp+fp+fn)||0))>1e-12)return null
    }
  }
  const faults=value.analysis?.fault_study
  if(faults?.selected_cases!==24||faults.fault_families!==15||!Array.isArray(faults.rows)||faults.rows.length!==51)return null
  const rows=faults.rows.filter((r:any)=>r.fault==='optional_timeout'&&r.checker==='full_agent')
  if(rows.length!==1||!Number.isInteger(rows[0].eligible_cases)||rows[0].eligible_cases<0||rows[0].eligible_cases>24)return null
  return value
}
