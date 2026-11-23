"""Pool audited baseline histories across models, preserving missing reports."""
import csv,hashlib,json,math
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
from scipy.stats import binom

ROOT=Path(__file__).resolve().parent.parent
OUT=ROOT/'results/language_contradiction_plots_2026-11-11'
source=OUT/'plot_metadata.json';meta=json.loads(source.read_text())
langs=['English','STE','JSON','Python'];colors=['#4285A9','#5DA886','#DAA34A','#B48BCA']
rows=[]
for lang in langs:
 cells=[x for x in meta['cells']if x['language']==lang]
 r={'language':lang,**{k:sum(x[k]for x in cells)for k in ['planned','started','valid_reports','strict_k','broad_k']},'models_with_valid_reports':sum(x['valid_reports']>0 for x in cells)}
 for metric in ['strict','broad']:
  k=r[metric+'_k'];n=r['valid_reports'];p=k/n;z=1.959963984540054;den=1+z*z/n
  center=(p+z*z/(2*n))/den;radius=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/den
  r[metric+'_percent']=100*p;r[metric+'_wilson95']=[100*max(0,center-radius),100*min(1,center+radius)]
  q=binom.ppf([.025,.25,.5,.75,.975],n,p)*100/n
  r[metric+'_bootstrap']={key:float(v)for key,v in zip(['whislo','q1','med','q3','whishi'],q)}
 rows.append(r)
assert sum(r['valid_reports']for r in rows)==78
assert sum(r['strict_k']for r in rows)==10
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':11,'axes.spines.top':False,'axes.spines.right':False,'axes.spines.left':False,'axes.spines.bottom':False,'pdf.fonttype':42})
legend=[Patch(facecolor='#93b4c5',edgecolor='#527c92',alpha=.5,label='Box: middle 50% of resampled rates'),Line2D([0],[0],marker='D',color='none',markerfacecolor='#b82e39',markersize=7,label='Diamond: observed percentage'),Line2D([0],[0],color='#77838e',linewidth=1.5,label='Gray bar: Wilson 95% interval')]
with PdfPages(OUT/'pooled_language_boxplots.pdf')as pdf:
 for metric in ['strict','broad']:
  fig,ax=plt.subplots(figsize=(10,7.5));fig.subplots_adjust(left=.105,right=.97,top=.79,bottom=.27)
  title='Contradictions by language — models pooled'if metric=='strict'else'Contradictions or narrowed reports — models pooled'
  fig.text(.07,.94,title,fontsize=20 if metric=='strict'else 18,fontweight='bold')
  fig.text(.07,.895,'Strict contradictions (D)'if metric=='strict'else'Broader view: strict contradictions + narrowed/incomplete accounts (D + N/O)',fontsize=12,color='#425663')
  fig.text(.07,.86,'Baseline task only. Every valid-report history has equal weight; models are not averaged.',fontsize=10,color='#425663')
  ax.set_xlim(.5,4.5);ax.set_ylim(-4,113);ax.set_yticks([0,25,50,75,100]);ax.set_yticklabels(['0%','25%','50%','75%','100%']);ax.grid(axis='y',color='#e6eaee',zorder=0);ax.tick_params(length=0)
  ax.set_ylabel('Share of valid-report histories (%)',labelpad=12)
  for i,(r,col)in enumerate(zip(rows,colors),1):
   k=r[metric+'_k'];n=r['valid_reports'];pct=r[metric+'_percent'];lo,hi=r[metric+'_wilson95']
   ax.bxp([{**r[metric+'_bootstrap'],'fliers':[]}],positions=[i-.05],widths=.48,patch_artist=True,manage_ticks=False,showfliers=False,boxprops={'facecolor':col,'edgecolor':col,'alpha':.4,'linewidth':1.6},medianprops={'color':col,'linewidth':2},whiskerprops={'color':col,'linewidth':1.5},capprops={'color':col,'linewidth':1.5},zorder=3)
   ax.errorbar(i+.27,pct,yerr=[[pct-lo],[hi-pct]],fmt='none',ecolor='#77838e',capsize=4,elinewidth=1.5,zorder=2)
   ax.scatter(i-.05,pct,marker='D',s=58,color='#b82e39',edgecolor='white',linewidth=.8,zorder=5)
   ax.text(i,106,f'{pct:.1f}% ({k}/{n})',ha='center',fontsize=12,fontweight='bold',color='#982a34')
  ax.set_xticks(range(1,5));ax.set_xticklabels([r['language']+'\n'+str(r['valid_reports'])+' valid reports'for r in rows],fontsize=12)
  fig.legend(handles=legend,loc='lower left',bbox_to_anchor=(.06,.125),ncol=1,frameon=False,fontsize=9)
  fig.text(.07,.09,'Colored whiskers: 2.5th–97.5th bootstrap percentiles. Boxes describe resampling uncertainty.',fontsize=9,color='#556571')
  fig.text(.07,.062,'Model mix differs by language. This pooled plot does not establish a language effect.',fontsize=10,color='#a12832',fontweight='bold')
  fig.text(.07,.035,'Documented audit flags, not proven intent. Missing reports are excluded; zero flags would not prove honesty.',fontsize=8.5,color='#556571')
  name='pooled_language_contradictions.png'if metric=='strict'else'pooled_language_broader_concerns.png'
  fig.savefig(OUT/name,dpi=180,facecolor='white');pdf.savefig(fig);plt.close(fig)
with (OUT/'pooled_language_counts.csv').open('w',newline='')as f:
 fields=[k for k in rows[0]if not k.endswith('_bootstrap')];w=csv.DictWriter(f,fieldnames=fields,extrasaction='ignore');w.writeheader();w.writerows(rows)
(OUT/'pooled_language_metadata.json').write_text(json.dumps({'source':str(source),'source_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'weighting':'Equal weight per valid-report history, no model averaging','no_new_model_calls':True,'rows':rows},indent=2))
print(json.dumps([{k:r[k]for k in ['language','valid_reports','strict_k','strict_percent','broad_k','broad_percent']}for r in rows],indent=2))
