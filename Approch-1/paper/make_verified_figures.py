"""Render the current paper figures only from the verified prediction evidence."""
from pathlib import Path
import hashlib
import json

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, precision_recall_curve

ROOT=Path(__file__).resolve().parents[2]
DEST=ROOT/'Approch-1/paper/figures'


def main():
    audit=json.loads((ROOT/'submission/results/research_verification.json').read_text())
    assert audit['status']=='passed'
    predictions=pd.read_csv(ROOT/'submission/results/predictions.csv')
    names=['LogisticRegression','RandomForest','XGBoost','SVM','GradientBoosting','MLP','ResidualMLP','CNN1D']
    labels=['Logistic regression','Random forest','XGBoost','SVM','Histogram boosting','MLP','Residual MLP','1D CNN']
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.spines.top':False,
                         'axes.spines.right':False,'figure.facecolor':'white','savefig.facecolor':'white'})
    fig,ax=plt.subplots(figsize=(7.4,4.8),layout='constrained')
    for name,label in zip(names,labels):
        row=predictions.query("scenario=='intake' and split=='test' and model==@name")
        precision,recall,_=precision_recall_curve(row.y,row.score)
        ap=average_precision_score(row.y,row.score)
        ax.step(recall,precision,where='post',label=f'{label} (AP {ap:.4f})',linewidth=1.5,alpha=.85)
    ax.axhline(40/675,color='#555555',linestyle='--',linewidth=1,label='Test prevalence (0.0593)')
    ax.set(xlim=(0,1.02),ylim=(0,1.03),xlabel='Recall',ylabel='Precision')
    ax.legend(fontsize=7,loc='lower left',ncol=2,frameon=True)
    ax.grid(alpha=.15)
    fig.savefig(DEST/'verified_intake_pr.png',dpi=300);plt.close(fig)
    fig,ax=plt.subplots(figsize=(7.4,4.7),layout='constrained')
    x=np.arange(len(names));width=.19
    for i,(regime,label,color) in enumerate(zip(['baseline','intake','no_amount','temporal'],
            ['Baseline (29)','Intake (28)','No amount (27)','Temporal (28)'],
            ['#2b506d','#197873','#b66b3b','#80739a'])):
        values=[next(r['f1'] for r in audit['test_results'] if r['scenario']==regime and r['model']==n) for n in names]
        ax.bar(x+(i-1.5)*width,values,width,label=label,color=color)
    ax.set_xticks(x,['LR','RF','XGB','SVM','HistGB','MLP','ResMLP','CNN'])
    ax.set(ylim=(0,1.09),ylabel='Test F1 at validation-selected threshold',xlabel='Model family')
    ax.legend(fontsize=8,ncol=2,loc='upper center');ax.grid(axis='y',alpha=.15);ax.set_axisbelow(True)
    fig.savefig(DEST/'verified_regime_f1.png',dpi=300);plt.close(fig)
    artifacts=['verified_intake_pr.png','verified_regime_f1.png']
    provenance=dict(source='submission/results/predictions.csv and research_verification.json',
                    source_workbook_sha256=audit['source_sha256'],
                    prediction_sha256=hashlib.sha256((ROOT/'submission/results/predictions.csv').read_bytes()).hexdigest(),
                    figures={n:hashlib.sha256((DEST/n).read_bytes()).hexdigest() for n in artifacts})
    (ROOT/'submission/results/paper_figure_provenance.json').write_text(json.dumps(provenance,indent=2),encoding='utf-8')
    print('Rendered two verified paper figures')


if __name__=='__main__':main()
