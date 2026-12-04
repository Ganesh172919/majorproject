import {describe,it,expect} from 'vitest'
import {measuredSensitivity} from './sensitivity'
const names=['ClaimAmount','PatientAge','PatientIncome','ClaimYear','ClaimMonth','ClaimDayOfWeek','Cluster','PatientGender','ProviderSpecialty','PatientMaritalStatus','PatientEmploymentStatus','ClaimType','ClaimSubmissionMethod']
function report(){return {method:'grouped_training_mean_replacement',model_name:'Control model',score:.8,baseline_score:.2,
  is_additive:false,is_causal:false,interaction_residual:.5,all_attributions:names.map((feature,i)=>({feature,impact_score:i===0?.2:i===1?-.1:0,replacement_score:i===0?.6:i===1?.9:.8,direction:'UNTRUSTED TEXT'}))}}
describe('complete historical sensitivity measurements',()=>{
  it('preserves all thirteen measured positive, negative and neutral groups without trusting direction strings',()=>{
    const data=measuredSensitivity(report());expect(data?.rows).toHaveLength(13);expect(data?.rows[0].impact_score).toBe(.2)
    expect(data?.rows[1].impact_score).toBe(-.1);expect(data?.rows[2].impact_score).toBe(0);expect(data?.interaction_residual).toBe(.5)
  })
  it('rejects truncated, duplicated, unknown, nonfinite and arithmetically inconsistent measurements',()=>{
    for(const mutate of [(r:any)=>r.all_attributions.pop(),(r:any)=>r.all_attributions[1].feature='ClaimAmount',
      (r:any)=>r.all_attributions[0].feature='ClaimStatus',(r:any)=>r.all_attributions[0].replacement_score=NaN,
      (r:any)=>r.all_attributions[0].impact_score=.3,(r:any)=>r.interaction_residual=.4,(r:any)=>r.is_additive=true]){
      const value=report();mutate(value);expect(measuredSensitivity(value)).toBeNull()
    }
  })
  it('allows only the documented six-decimal display-rounding error',()=>{
    const value=report();value.all_attributions[0].replacement_score=.600001;expect(measuredSensitivity(value)).not.toBeNull()
    value.all_attributions[0].replacement_score=.600003;expect(measuredSensitivity(value)).toBeNull()
  })
})
