"""Restore ignored arrays from the authorized workbook and fitted preprocessors.

No estimator or preprocessor is fitted or replaced. Source identity is checked
before writing anything. --legacy also restores the old service's frozen arrays.
"""
import argparse
import hashlib
import json
from pathlib import Path
import shutil

import joblib
import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split

from common import ROOT, OUT, frame


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--legacy',action='store_true')
    args=parser.parse_args()
    source=ROOT/'Health Insurance Fraud Claims.xlsx'
    expected=json.loads((OUT/'results/run_manifest.json').read_text())['source_sha256']
    if hashlib.sha256(source.read_bytes()).hexdigest()!=expected:
        raise ValueError('Authorized workbook hash differs from submitted evidence')
    raw=pd.read_excel(source); data=frame(raw)
    y=raw.ClaimLegitimacy.map({'Fraud':1,'Legitimate':0}).to_numpy()
    if pd.isna(y).any():raise ValueError('Unknown outcome label')
    ids=np.arange(len(raw))
    train,temp=train_test_split(ids,test_size=.3,random_state=42,stratify=y)
    val,test=train_test_split(temp,test_size=.5,random_state=42,stratify=y[temp])
    random=dict(train=train,val=val,test=test)
    ordered=data.ClaimDate.sort_values().to_numpy()
    cut1,cut2=ordered[int(.7*len(raw))-1],ordered[int(.85*len(raw))-1]
    temporal=dict(train=ids[data.ClaimDate<=cut1],val=ids[(data.ClaimDate>cut1)&(data.ClaimDate<=cut2)],
                  test=ids[data.ClaimDate>cut2])
    (OUT/'data').mkdir(exist_ok=True)
    for scenario in ['baseline','intake','no_amount','temporal']:
        prep=joblib.load(OUT/'models'/scenario/'preprocessor.joblib')
        splits=temporal if scenario=='temporal' else random
        for split,ix in splits.items():
            np.save(OUT/'data'/f'{scenario}_X_{split}.npy',prep.transform(data.iloc[ix]).astype('float32'))
            np.save(OUT/'data'/f'{scenario}_y_{split}.npy',y[ix])
        pd.DataFrame([dict(source_row=int(i)+2,claim_id=raw.ClaimID.iloc[i],split=split)
                      for split,ix in splits.items() for i in ix]).to_csv(OUT/'data'/f'{scenario}_split_manifest.csv',index=False)
    # Recompute local prediction evidence from the submitted checkpoints. This is
    # inference only; training provenance and thresholds are not changed.
    from common import CLASSICAL,NEURAL,load_model,scores
    records=[]
    for scenario in ['baseline','intake','no_amount','temporal']:
        splits=temporal if scenario=='temporal' else random
        for name in CLASSICAL+NEURAL:
            model=load_model(scenario,name)
            for split in ['val','test']:
                x=np.load(OUT/'data'/f'{scenario}_X_{split}.npy')
                sc=scores(model,x,name in NEURAL)
                records.extend(dict(scenario=scenario,model=name,split=split,source_row=int(i)+2,y=int(y[i]),score=float(v))
                               for i,v in zip(splits[split],sc))
    pd.DataFrame(records).to_csv(OUT/'results/predictions.csv',index=False)
    if args.legacy:
        directory=ROOT/'Approch-1/data/processed'
        prep=joblib.load(directory/'preprocessor.joblib')
        for split,ix in random.items():
            x=prep.transform(data.iloc[ix])
            np.save(directory/f'X_{split}.npy',x);np.save(directory/f'y_{split}.npy',y[ix])
            dl=ROOT/'Approch-2-DL/results/processed';dl.mkdir(parents=True,exist_ok=True)
            np.save(dl/f'X_{split}.npy',x);np.save(dl/f'y_{split}.npy',y[ix])
        raw_copy=ROOT/'Approch-1/data/raw'/source.name
        if raw_copy.exists() and hashlib.sha256(raw_copy.read_bytes()).hexdigest()!=expected:
            raise ValueError('Existing legacy raw copy differs; it was not overwritten')
        raw_copy.parent.mkdir(parents=True,exist_ok=True)
        if not raw_copy.exists():shutil.copyfile(source,raw_copy)
    print('Restored local private inputs without fitting or modifying checkpoints.')


if __name__=='__main__':main()
