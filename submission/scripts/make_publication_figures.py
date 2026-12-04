"""Scientific figures from the verified matched-study receipt, without row data."""
from pathlib import Path
import hashlib,json
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
matplotlib.rcParams.update({'pdf.fonttype':42,'ps.fonttype':42,'font.family':'DejaVu Sans'})

ROOT=Path(__file__).resolve().parents[2]


def main():
    source=ROOT/'submission/results/publication_study.json';result=json.loads(source.read_text())
    receipt=json.loads((ROOT/'submission/results/publication_study_verification.json').read_text())
    assert receipt['status']=='passed' and receipt['result_sha256']==hashlib.sha256(source.read_bytes()).hexdigest()
    out=ROOT/'Approch-1/paper/figures';out.mkdir(exist_ok=True)
    fig,ax=plt.subplots(figsize=(3.5,2.8));ax.set(xlim=(0,10),ylim=(0,10));ax.axis('off')
    boxes=[('Frozen intake model','28 features; raw score and grouped TreeSHAP'),
           ('Bounded local investigator','At most three actual model-tool requests'),
           ('Consistency and reference critic','Scores, sums, sets, candidates and pointers'),
           ('Browser and human reviewer','Content digest; no automatic adjudication')]
    for i,(title,body) in enumerate(boxes):
        y=7.85-i*2.35
        ax.add_patch(FancyBboxPatch((.2,y),9.6,1.8,boxstyle='round,pad=.04',facecolor='#edf4f8',edgecolor='#183d56'))
        ax.text(5,y+1.16,title,ha='center',va='center',fontsize=10,fontweight='bold',color='#183d56')
        ax.text(5,y+.53,body,ha='center',va='center',fontsize=8.2,color='#183d56')
        if i<3:ax.annotate('',xy=(5,y-.52),xytext=(5,y-.07),arrowprops={'arrowstyle':'->','color':'#183d56','lw':1.3})
    fig.tight_layout(pad=.25)
    for extension in ('png','pdf','svg'):fig.savefig(out/('publication_evidence_path.'+extension),dpi=600)
    plt.close(fig)
    names=['without_cost_proxy','without_rules','without_uncertainty'];labels=['Cost proxy','Rules','Uncertainty']
    fig,ax=plt.subplots(figsize=(3.5,2.9));series={}
    for cohort,offset,color,marker in [('validation',-.10,'#30628c','o'),('test',.10,'#008d80','s')]:
        effects=[result['analysis']['cohorts'][cohort]['paired_effects'][name]['effects']['legitimate_referral_rate'] for name in names]
        x=[r['difference']*100 for r in effects];lo=[(r['difference']-r['ci95'][0])*100 for r in effects];hi=[(r['ci95'][1]-r['difference'])*100 for r in effects]
        ax.errorbar(x,[i+offset for i in range(3)],xerr=[lo,hi],fmt=marker,color=color,capsize=3,label=cohort.capitalize(),markersize=5)
        series[cohort]=effects
    ax.set_yticks(range(3),labels);ax.invert_yaxis();ax.axvline(0,color='#88939b',lw=.8)
    ax.set(xlabel='Legitimate-labelled referral rate\nFull minus removal (percentage points)',xlim=(-1,35))
    ax.tick_params(labelsize=9);ax.xaxis.label.set_fontsize(9);ax.legend(fontsize=8,frameon=False,loc='lower right');ax.grid(axis='x',alpha=.2)
    fig.tight_layout(pad=.5)
    for extension in ('png','pdf','svg'):fig.savefig(out/('publication_paired_workload.'+extension),dpi=600)
    plt.close(fig)
    metadata={'source_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'paired_effects_used':series,
              'figure_sha256':{n:hashlib.sha256((out/n).read_bytes()).hexdigest() for stem in ['publication_evidence_path','publication_paired_workload'] for ext in ('png','pdf','svg') for n in [stem+'.'+ext]}}
    (ROOT/'submission/results/publication_figures.json').write_text(json.dumps(metadata,indent=2)+'\n')
    print('Built two publication figures from verified aggregate evidence.')


if __name__=='__main__':main()
