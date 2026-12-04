"""Draw the current independent service boundaries without clinical claims."""
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

ROOT=Path(__file__).resolve().parents[2]
FIGURES=ROOT/'submission/figures'


def main():
    FIGURES.mkdir(exist_ok=True)
    fig,axis=plt.subplots(figsize=(10.5,5.0))
    fig.subplots_adjust(left=.01,right=.99,top=.98,bottom=.02)
    axis.set(xlim=(0,10.5),ylim=(0,5));axis.axis('off')
    ink='#17324d'
    def box(x,y,w,h,title,body,color):
        axis.add_patch(FancyBboxPatch((x,y),w,h,boxstyle='round,pad=0.06,rounding_size=0.05',
            linewidth=1.4,edgecolor=ink,facecolor=color))
        axis.text(x+w/2,y+h-.25,title,ha='center',va='center',fontsize=15,fontweight='bold',color=ink)
        axis.text(x+w/2,y+.36,body,ha='center',va='center',fontsize=13,color=ink,linespacing=1.35)
    box(2.65,3.95,5.2,.83,'React interface (English, INR, IST)','Compiled SPA served by the gateway','#e5f3fa')
    box(2.65,2.72,5.2,.87,'Express gateway :3000','INR conversion, authentication and admission limits','#e9f6ef')
    axis.annotate('',xy=(5.25,3.62),xytext=(5.25,3.92),arrowprops={'arrowstyle':'->','color':ink,'lw':1.6})
    entries=[(.12,'ML inference :8000','Six classical / five neural\nFrozen model checkpoints','#e5f3fa'),
             (3.65,'Research portal :8001','Accounts, saved claims, Agent K\nConsent and local policy','#fff4d8'),
             (7.18,'Agent service :8020','Bounded evidence investigator\nLegacy rule chain retained','#f2e9fb')]
    axis.plot([5.25,5.25],[2.67,2.50],color=ink,linewidth=1.5)
    axis.plot([1.705,8.765],[2.50,2.50],color=ink,linewidth=1.5)
    for x,title,body,color in entries:
        box(x,1.10,3.17,1.22,title,body,color)
        axis.annotate('',xy=(x+1.585,2.36),xytext=(x+1.585,2.50),
            arrowprops={'arrowstyle':'->','color':ink,'lw':1.5})
    axis.annotate('',xy=(6.80,.94),xytext=(8.65,.94),arrowprops={'arrowstyle':'->','color':ink,'lw':1.5})
    axis.text(5.25,.73,'Agent → portal: up to 3 authenticated model-evidence requests; verified XAI and rechecks.',
        ha='center',va='center',fontsize=13,color=ink)
    axis.text(5.25,.20,'Separate portable lab :8080 uses saved models and fabricated inputs.',
        ha='center',va='center',fontsize=13,color=ink)
    fig.savefig(FIGURES/'system_architecture_current.png',dpi=200)
    fig.savefig(FIGURES/'system_architecture_current.svg')
    plt.close(fig)
    # Wider companion preserves readable labels in the existing slide picture frame.
    fig,axis=plt.subplots(figsize=(10.5,2.7))
    fig.subplots_adjust(left=.01,right=.99,top=.98,bottom=.02)
    axis.set(xlim=(0,10.5),ylim=(0,2.7));axis.axis('off')
    box(2.65,1.85,5.2,.65,'Gateway :3000 / compiled React SPA','','#e9f6ef')
    axis.plot([5.25,5.25],[1.82,1.65],color=ink,linewidth=1.5)
    axis.plot([1.705,8.765],[1.65,1.65],color=ink,linewidth=1.5)
    for x,title,body,color in [(.12,'ML inference :8000','Six classical / five neural','#e5f3fa'),
             (3.65,'Research portal :8001','Accounts, Agent K, local policy','#fff4d8'),
             (7.18,'Agent service :8020','Bounded evidence tools + old chain','#f2e9fb')]:
        box(x,.35,3.17,1.0,title,body,color)
        axis.annotate('',xy=(x+1.585,1.39),xytext=(x+1.585,1.65),arrowprops={'arrowstyle':'->','color':ink,'lw':1.5})
    axis.text(5.25,.06,'Agent → portal: authenticated evidence tools (max 3). Localhost; separate lab :8080.',ha='center',fontsize=12,color=ink)
    fig.savefig(FIGURES/'system_architecture_slide.png',dpi=200)
    fig.savefig(FIGURES/'system_architecture_slide.svg')
    plt.close(fig)


if __name__=='__main__':main()
