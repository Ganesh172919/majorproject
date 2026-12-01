"""Run the predeclared modern TabM comparison locally; preserve legacy artifacts.

Training writes only the modern_tabm model directory and modern result files.
Use --verify-only to replay the saved models and independently check the report.
"""
from __future__ import annotations

import argparse
import copy
from datetime import datetime,timezone
import hashlib
import importlib.metadata
import json
from pathlib import Path
import platform
import random
import time

from modern_tabm import ROOT,PROTOCOL,unpack_features,make_model,predict,load_checkpoint
import joblib
import numpy as np
import pandas as pd
import torch
from sklearn.metrics import average_precision_score,brier_score_loss
from common import OUT,metrics,select_threshold,frame

DEST=ROOT/'Approch-2-DL/models/modern_tabm'
REPORT=OUT/'results/modern_baseline.json'


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def save(path,value):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(value,indent=2,allow_nan=False),encoding='utf-8')


def diagnostics(y,score,threshold):
    result=metrics(y,score,threshold)
    result['brier']=float(brier_score_loss(y,score))
    edges=np.linspace(0,1,11);bin_id=np.minimum(np.searchsorted(edges,score,side='right')-1,9)
    result['ece_10_bins']=float(sum(np.mean(bin_id==b)*abs(np.mean(score[bin_id==b])-np.mean(y[bin_id==b]))
                                 for b in range(10) if np.any(bin_id==b)))
    return result


def paired_intervals(y,score,threshold,reference,reference_threshold):
    """Paired stratified test bootstrap; fixed fitted models and thresholds."""
    rng=np.random.default_rng(20261201)
    pos=np.flatnonzero(y==1);neg=np.flatnonzero(y==0);deltas=[]
    def f1(yy,pp):
        tp=int(np.sum(yy&pp));fp=int(np.sum((1-yy)&pp));fn=int(np.sum(yy&~pp))
        return 2*tp/(2*tp+fp+fn) if 2*tp+fp+fn else 0.
    for _ in range(1000):
        ix=np.r_[rng.choice(pos,len(pos),replace=True),rng.choice(neg,len(neg),replace=True)]
        yy=y[ix]
        deltas.append([f1(yy,score[ix]>=threshold)-f1(yy,reference[ix]>=reference_threshold),
                       average_precision_score(yy,score[ix])-average_precision_score(yy,reference[ix])])
    return dict(replicates=1000,seed=20261201,method='paired stratified resampling at fixed models and validation thresholds',
                interpretation='Conditional on the observed source and class counts; excludes retraining and external-domain uncertainty.',
                intervals={k:np.quantile(np.asarray(deltas)[:,i],[.025,.975]).tolist() for i,k in enumerate(['delta_f1','delta_ap'])})


def inputs(scenario):
    contract=json.loads((OUT/'models'/scenario/'contract.json').read_text())
    prep=joblib.load(OUT/'models'/scenario/'preprocessor.joblib')
    cardinalities=[len(c) for c in prep.named_transformers_['cat'].named_steps['onehotencoder'].categories_]
    forbidden={'ClaimStatus','ClaimLegitimacy','ClaimID','PatientID','ProviderID'}
    if forbidden.intersection(contract['numeric']+contract['categorical']):raise ValueError('Forbidden feature')
    if 'Cluster' in contract['numeric']:raise ValueError('Modern intake comparisons must exclude Cluster')
    raw=pd.read_excel(ROOT/'Health Insurance Fraud Claims.xlsx')
    source=frame(raw)
    labels=raw.ClaimLegitimacy.map({'Fraud':1,'Legitimate':0}).to_numpy()
    split_manifest=pd.read_csv(OUT/'data'/f'{scenario}_split_manifest.csv')
    if len(split_manifest)!=len(raw) or not split_manifest.source_row.is_unique:
        raise ValueError('Modern comparison split coverage/overlap mismatch')
    arrays={}
    for split in ['train','val','test']:
        x=np.load(OUT/'data'/f'{scenario}_X_{split}.npy')
        y=np.load(OUT/'data'/f'{scenario}_y_{split}.npy').astype('int64')
        ix=split_manifest.loc[split_manifest.split==split,'source_row'].to_numpy()-2
        if not np.array_equal(y,labels[ix]) or not np.allclose(x,prep.transform(source.iloc[ix]),atol=1e-6):
            raise ValueError('Frozen modern comparison inputs differ from authorized source rows')
        arrays[split]=(*unpack_features(x,len(contract['numeric']),cardinalities),y)
    return contract,cardinalities,arrays


def train_seed(scenario,seed,arrays,cardinalities):
    random.seed(seed);np.random.seed(seed);torch.manual_seed(seed)
    train_num,train_cat,y=arrays['train'];val_num,val_cat,vy=arrays['val']
    model,bins=make_model(train_num,cardinalities)
    opt=torch.optim.AdamW(model.parameters(),lr=PROTOCOL['optimizer']['learning_rate'],weight_decay=PROTOCOL['optimizer']['weight_decay'])
    weight=torch.tensor((len(y)-y.sum())/y.sum(),dtype=torch.float32)
    loss_fn=torch.nn.BCEWithLogitsLoss(pos_weight=weight)
    targets=torch.from_numpy(y.astype('float32'))
    generator=torch.Generator().manual_seed(seed)
    best=-1.;stale=0;best_epoch=0;state=None;history=[];start=time.perf_counter()
    for epoch in range(1,PROTOCOL['max_epochs']+1):
        model.train();total=0.
        order=torch.randperm(len(y),generator=generator)
        for batch in order.split(PROTOCOL['batch_size']):
            opt.zero_grad(set_to_none=True)
            logits=model(train_num[batch],train_cat[batch]).squeeze(-1)
            loss=loss_fn(logits,targets[batch,None].expand_as(logits))
            loss.backward();opt.step();total+=float(loss.detach())*len(batch)
        val_scores=predict(model,val_num,val_cat);ap=float(average_precision_score(vy,val_scores))
        history.append(dict(epoch=epoch,training_loss=total/len(y),validation_ap=ap))
        if ap>best+1e-9:
            best=ap;best_epoch=epoch;stale=0;state=copy.deepcopy(model.state_dict())
        else:stale+=1
        if epoch%10==0:print(f'{scenario} seed {seed}: epoch {epoch}, val AP {ap:.4f}',flush=True)
        if stale>=PROTOCOL['patience']:break
    model.load_state_dict(state);model.eval()
    path=DEST/scenario/f'seed_{seed}.pt';path.parent.mkdir(parents=True,exist_ok=True)
    torch.save(dict(state_dict=state,bins=bins,n_numeric=train_num.shape[1],cardinalities=cardinalities,
                    seed=seed,scenario=scenario,protocol=PROTOCOL),path)
    save(OUT/'results'/f'modern_{scenario}_seed_{seed}_training.json',dict(best_epoch=best_epoch,epochs=len(history),
         training_seconds=time.perf_counter()-start,parameters=sum(p.numel() for p in model.parameters()),history=history))
    print(f'Saved {scenario}/seed {seed}: best epoch {best_epoch}',flush=True)


def evaluate():
    records=[];scenario_results=[]
    for scenario in PROTOCOL['scenarios']:
        contract,cardinalities,arrays=inputs(scenario)
        val_scores=[];test_scores=[];seed_rows=[]
        for seed in PROTOCOL['seeds']:
            path=DEST/scenario/f'seed_{seed}.pt';model,checkpoint=load_checkpoint(path)
            if checkpoint['n_numeric']!=len(contract['numeric']) or checkpoint['cardinalities']!=cardinalities:
                raise ValueError('Modern checkpoint/feature contract mismatch')
            # Embedding breakpoints must reproduce a train-only quantile fit.
            from rtdl_num_embeddings import compute_bins
            expected=compute_bins(arrays['train'][0],n_bins=PROTOCOL['embeddings']['n_bins'])
            if any(not torch.equal(a,b) for a,b in zip(expected,checkpoint['bins'])):
                raise ValueError('Embedding bins do not match a training-only fit')
            val=predict(model,*arrays['val'][:2]);test=predict(model,*arrays['test'][:2]);threshold=select_threshold(arrays['val'][2],val)
            training=json.loads((OUT/'results'/f'modern_{scenario}_seed_{seed}_training.json').read_text())
            # Replay the declared numerical tie tolerance used during training;
            # floating-point changes below 1e-9 must not replace an earlier epoch.
            best_record={'validation_ap':-1.,'epoch':0}
            for row in training['history']:
                if row['validation_ap']>best_record['validation_ap']+1e-9:best_record=row
            if training['best_epoch']!=best_record['epoch'] or not np.isclose(
                    average_precision_score(arrays['val'][2],val),best_record['validation_ap'],rtol=0,atol=1e-12):
                raise ValueError('Modern checkpoint does not reproduce its best validation history')
            if training['parameters']!=sum(p.numel() for p in model.parameters()):
                raise ValueError('Modern checkpoint parameter count differs from its training record')
            val_scores.append(val);test_scores.append(test)
            seed_rows.append(dict(seed=seed,threshold=threshold,validation=diagnostics(arrays['val'][2],val,threshold),
                                  test=diagnostics(arrays['test'][2],test,threshold)))
            records.append(dict(path=path.relative_to(ROOT).as_posix(),sha256=sha(path)))
        val=np.mean(val_scores,axis=0);test=np.mean(test_scores,axis=0);threshold=select_threshold(arrays['val'][2],val)
        from common import load_model,scores
        reference=scores(load_model(scenario,'RandomForest'),np.load(OUT/'data'/f'{scenario}_X_test.npy'))
        registry=json.loads((OUT/'results/registry.json').read_text())
        rt=next(r['threshold'] for r in registry if r['scenario']==scenario and r['model']=='RandomForest')
        scenario_results.append(dict(scenario=scenario,n=len(test),positives=int(arrays['test'][2].sum()),
          feature_count=contract['feature_count'],seed_results=seed_rows,
          across_seed_test={key:dict(mean=float(np.mean([r['test'][key] for r in seed_rows])),
                                    sample_sd=float(np.std([r['test'][key] for r in seed_rows],ddof=1))) for key in ['f1','ap','recall','brier']},
          seed_ensemble=dict(threshold=threshold,validation=diagnostics(arrays['val'][2],val,threshold),
                             test=diagnostics(arrays['test'][2],test,threshold)),
          reference_random_forest=diagnostics(arrays['test'][2],reference,rt),
          paired_ensemble_minus_reference=paired_intervals(arrays['test'][2],test,threshold,reference,rt)))
    return records,scenario_results


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--verify-only',action='store_true');args=parser.parse_args()
    torch.set_num_threads(2);torch.use_deterministic_algorithms(True)
    audit=json.loads((OUT/'results/research_verification.json').read_text())
    if audit['status']!='passed':raise ValueError('Run the shared research audit first')
    if sha(ROOT/'Health Insurance Fraud Claims.xlsx')!=audit['source_sha256']:raise ValueError('Source identity mismatch')
    # Verify that the old checkpoints and preprocessing remain unchanged.
    preserved={p:sha(p) for base in [OUT/'models',ROOT/'Approch-1/models',ROOT/'Approch-2-DL/models']
               for p in base.rglob('*') if p.suffix in {'.pt','.joblib'} and 'modern_tabm' not in p.parts}
    if not args.verify_only:
        if DEST.exists() and any(DEST.rglob('*.pt')):raise FileExistsError('Modern checkpoints already exist; use --verify-only')
        save(OUT/'results/modern_protocol.json',dict(declared_at_utc=datetime.now(timezone.utc).isoformat(),protocol=PROTOCOL,
             source_sha256=audit['source_sha256'],split_manifest_sha256={s:sha(OUT/'data'/f'{s}_split_manifest.csv') for s in PROTOCOL['scenarios']}))
        for scenario in PROTOCOL['scenarios']:
            _,cardinalities,arrays=inputs(scenario)
            for seed in PROTOCOL['seeds']:train_seed(scenario,seed,arrays,cardinalities)
    records,results=evaluate()
    if any(sha(p)!=h for p,h in preserved.items()):raise ValueError('A pre-existing checkpoint was modified')
    if args.verify_only:
        saved=json.loads(REPORT.read_text())
        if saved['checkpoints']!=records:raise ValueError('Modern checkpoint hash mismatch')
        if saved['results']!=results:raise ValueError('Recomputed modern results differ from report')
        save(OUT/'results/modern_verification.json',dict(status='passed',verified_at_utc=datetime.now(timezone.utc).isoformat(),
             checkpoints_verified=len(records),train_only_embedding_bins=True,validation_thresholds_recomputed=True,
             result_rows_reproduced=2*(len(PROTOCOL['seeds'])+1)*len(PROTOCOL['scenarios']),legacy_checkpoints_unchanged=True,
             result_sha256=sha(REPORT),protocol_sha256=sha(OUT/'results/modern_protocol.json'),source_sha256=audit['source_sha256']))
        print('Modern baseline verification passed',flush=True);return
    report=dict(status='completed',generated_at_utc=datetime.now(timezone.utc).isoformat(),source_sha256=audit['source_sha256'],
                protocol=PROTOCOL,checkpoints=records,results=results,legacy_checkpoints_unchanged=True,
                runtime=dict(python=platform.python_version(),torch=torch.__version__,numpy=np.__version__,
                             tabm=importlib.metadata.version('tabm'),rtdl_num_embeddings=importlib.metadata.version('rtdl_num_embeddings')),
                scope='Supplementary retrospective modern-method comparison; deployed model selection is unchanged.')
    save(REPORT,report)
    print(json.dumps([dict(scenario=r['scenario'],ensemble=r['seed_ensemble']['test'],reference=r['reference_random_forest']) for r in results],indent=2),flush=True)


if __name__=='__main__':main()
