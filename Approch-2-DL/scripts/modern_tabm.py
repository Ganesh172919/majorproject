"""Official TabM model adapter for the fixed, train-only project contract."""
from pathlib import Path
import sys
import os

ROOT=Path(__file__).resolve().parents[2]
# Isolated local authoring dependencies are optional. Clean installations use
# the hash-pinned requirements file, without changing the deployed model stack.
LOCAL_DEPS=Path(os.environ.get('TABM_PACKAGE_DIR',str(ROOT/'.build/modern-deps')))
if LOCAL_DEPS.is_dir():sys.path.insert(0,str(LOCAL_DEPS))
sys.path.insert(0,str(ROOT/'submission/scripts'))

import numpy as np
import torch
from tabm import TabM
from rtdl_num_embeddings import PiecewiseLinearEmbeddings,compute_bins

PROTOCOL={
    'name':'TabM with train-only piecewise-linear numerical embeddings',
    'official_implementation':'https://github.com/yandex-research/tabm',
    'tabm_version':'0.0.3','rtdl_num_embeddings_version':'0.0.12',
    'scenarios':['intake','temporal'],'seeds':[42,43,44],
    'architecture':dict(n_blocks=2,d_block=128,dropout=.1,k=16,arch_type='tabm'),
    'embeddings':dict(n_bins=16,d_embedding=8,activation=False,version='B'),
    'optimizer':dict(name='AdamW',learning_rate=.002,weight_decay=.0003),
    'batch_size':128,'max_epochs':100,'patience':15,'selection':'validation AP, earliest epoch at ties',
    'positive_weight':'training negatives / training positives',
    'training_loss':'mean of independent member weighted BCE losses',
    'inference':'mean member sigmoid probabilities; never sigmoid of mean logits',
    'threshold':'validation F1, larger threshold at ties',
    'seed_aggregation':'arithmetic mean of all three predeclared seed probabilities, threshold from their validation mean',
    'budget_scope':'CPU-constrained fixed configuration; no hyperparameter search or exact paper-benchmark replication',
    'test_scope':'Previously reviewed internal test partitions. No external or prospective validation.',
}


def unpack_features(x,n_numeric,cardinalities):
    """Invert the stored one-hot contract without learning from held-out rows."""
    x=np.asarray(x,dtype='float32')
    numeric=torch.from_numpy(x[:,:n_numeric].copy())
    cats=[];offset=n_numeric
    for count in cardinalities:
        block=x[:,offset:offset+count]
        if not np.all((block==0)|(block==1)) or not np.all(block.sum(axis=1)==1):
            raise ValueError('Unknown or invalid category in frozen one-hot contract')
        cats.append(block.argmax(axis=1));offset+=count
    if offset!=x.shape[1]:raise ValueError('Feature dimensions do not match the declared contract')
    return numeric,torch.tensor(np.column_stack(cats),dtype=torch.long)


def make_model(train_numeric,cardinalities,bins=None):
    if bins is None:bins=compute_bins(train_numeric,n_bins=PROTOCOL['embeddings']['n_bins'])
    embedding_options={k:v for k,v in PROTOCOL['embeddings'].items() if k!='n_bins'}
    embeddings=PiecewiseLinearEmbeddings(bins,**embedding_options)
    model=TabM.make(n_num_features=train_numeric.shape[1],cat_cardinalities=cardinalities,
                    num_embeddings=embeddings,d_out=1,**PROTOCOL['architecture'])
    return model,bins


def predict(model,numeric,categorical):
    model.eval();parts=[]
    with torch.inference_mode():
        for start in range(0,len(numeric),256):
            logits=model(numeric[start:start+256],categorical[start:start+256]).squeeze(-1)
            parts.append(logits.sigmoid().mean(dim=1).numpy())
    return np.concatenate(parts)


def load_checkpoint(path):
    checkpoint=torch.load(path,map_location='cpu',weights_only=True)
    if checkpoint['protocol']!=PROTOCOL:raise ValueError('Checkpoint protocol differs from the declared experiment')
    bins=checkpoint['bins']
    model,_=make_model(torch.zeros((1,checkpoint['n_numeric'])),checkpoint['cardinalities'],bins=bins)
    model.load_state_dict(checkpoint['state_dict']);model.eval()
    return model,checkpoint
