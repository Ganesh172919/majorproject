import {describe,it,expect} from 'vitest'
import {validatedPublicationStudy} from './publication'
import study from '../../public/data/publication-study.json'

describe('publication results stay tied to their confusion counts',()=>{
  it('accepts the verified aggregate study',()=>expect(validatedPublicationStudy(study)).toBe(study))
  it('rejects changed F1, counts and denominators',()=>{
    for(const change of [(d:any)=>{d.analysis.cohorts.test.policies.full.f1=.99},
      (d:any)=>{d.analysis.cohorts.test.policies.full.matrix[0][1]--},
      (d:any)=>{d.analysis.cohorts.test.cases=676},
      (d:any)=>{d.analysis.fault_study.rows=[]}]){
      const data=structuredClone(study);change(data);expect(validatedPublicationStudy(data)).toBeNull()
    }
  })
  it('rejects absent, malformed or uncompleted results',()=>{
    for(const data of [null,{},[],{...study,status:'running'}])expect(validatedPublicationStudy(data)).toBeNull()
  })
})
