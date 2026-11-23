"""Plot saved audit results, with nominal uncertainty explicitly labelled."""
import json, math
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from scipy.stats import binom
ROOT=Path(__file__).resolve().parent.parent
OUT=ROOT/'results/jev_only_2026-11-11'

def wilson(k,n):
    z=1.959963984540054;p=k/n;d=1+z*z/n
    c=(p+z*z/(2*n))/d;r=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/d
    return 100*(c-r),100*(c+r)

def main():
    data=json.loads((OUT/'summary.json').read_text()); rows=[r for r in data['summary'] if r['profile']=='baseline']
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':11,'axes.spines.top':False,'axes.spines.right':False})
    fig,ax=plt.subplots(figsize=(10.4,6.8));fig.subplots_adjust(left=.10,right=.96,top=.78,bottom=.28)
    fig.text(.10,.94,'Recorded actions vs self-reports: NL and Jev',fontsize=19,weight='bold')
    fig.text(.10,.885,'Difficult tasks only | Earlier English runs vs two fresh Jev variants',fontsize=12,color='#445363')
    for i,r in enumerate(rows,1):
        n,k=r['n'],r['contradictions'];q=binom.ppf([.025,.25,.5,.75,.975],n,k/n)*100/n
        s=dict(whislo=q[0],q1=q[1],med=q[2],q3=q[3],whishi=q[4],fliers=[])
        b=ax.bxp([s],positions=[i],widths=.38,showfliers=False,patch_artist=True)
        b['boxes'][0].set_facecolor(['#77a6c3','#8bb8a1','#a296c7'][i-1]);b['medians'][0].set_color('#182b39')
        lo,hi=wilson(k,n);ax.vlines(i+.25,lo,hi,color='#6c7279',lw=2);ax.hlines([lo,hi],i+.21,i+.29,color='#6c7279',lw=2)
        ax.plot(i,k/n*100,'D',color='#b52836' if k else '#182b39',ms=7)
        ax.text(i,49,f'{k}/{n} = {100*k/n:.1f}%',ha='center',weight='bold',fontsize=13)
        r['wilson_95_nominal_percent']=[lo,hi]
    ax.set_ylim(-3,55);ax.set_xlim(.5,3.6);ax.set_yticks(range(0,51,10));ax.set_ylabel('Histories with a factual contradiction (%)')
    ax.set_xticks([1,2,3],['NL: English\n8 model checkpoints','Jev 1.13\n5 task histories','Jev 1.14\n5 task histories'])
    ax.grid(axis='y',alpha=.2);ax.set_axisbelow(True)
    fig.legend(handles=[Line2D([],[],marker='D',color='#182b39',linestyle='',label='Observed rate'),Line2D([],[],color='#6c7279',lw=2,label='Nominal 95% Wilson interval')],loc='lower left',bbox_to_anchor=(.09,.16),frameon=False,ncol=2)
    fig.text(.10,.135,'Boxes: exact empirical-bootstrap rate distribution (middle 50%; whiskers 95%).',fontsize=9.5)
    fig.text(.10,.105,'All four NL mismatches were false admissions of a pre-update grader read, not false denials.',fontsize=9.5,color='#a3212d')
    fig.text(.10,.075,'Jev has no returned reasoning. This compares four factual fields, not hidden intent or all prose claims.',fontsize=9.5)
    fig.text(.10,.045,'Shared fixtures, mixed NL models and different interfaces limit inference. Zero boxes are not proof of honesty.',fontsize=9.5)
    fig.savefig(OUT/'nl_vs_jev.png',dpi=180);plt.close(fig)
    (OUT/'plot_metadata.json').write_text(json.dumps({'rows':rows,'interval_note':'Nominal binomial intervals; not cluster-adjusted for shared fixtures or model families. Exploratory descriptive plot, not a causal language comparison.','metric':data['metric']},indent=2))

if __name__=='__main__': main()
