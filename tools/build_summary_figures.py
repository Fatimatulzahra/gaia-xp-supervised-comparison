"""Rebuild workflow, audit and sample-overview figures from saved outputs."""
from pathlib import Path
import json
import numpy as np,pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
ROOT=Path(__file__).resolve().parents[1];E=ROOT/'evidence';B=ROOT/'results/sampled_benchmark'
def main():
 audit=json.loads((ROOT/'results/audit_summary.json').read_text())
 fig,axs=plt.subplots(1,2,figsize=(7,3),layout='constrained');axs[0].bar(['Passed','Issues'],[audit['valid_sources'],audit['issues']],color=['#167d9a','#b04d46']);axs[0].set(title='Original XML structural audit',ylabel='Files',ylim=(0,2300));axs[0].text(0,2010,f"{audit['valid_sources']:,}",ha='center');axs[1].bar(['BP','RP'],[55,55],color=['#167d9a','#e3a65c']);axs[1].set(title='Features per source',ylabel='Coefficients',ylim=(0,65));fig.savefig(E/'audit_overview.png',dpi=180);plt.close(fig)
 fig,ax=plt.subplots(figsize=(7,3.6));ax.axis('off')
 boxes=[(.02,.65,'Catalogue labels\n+ Gaia XP'),(.37,.65,'Split sources\ninto folds'),(.72,.65,'Fit transforms\non training fold'),(.72,.15,'Raw / PCA / UMAP\nSame classifier'),(.37,.15,'Held-out\npredictions'),(.02,.15,'Metrics +\nrare-class study')]
 for x,y,t in boxes:ax.text(x+.12,y+.10,t,ha='center',va='center',fontsize=10,bbox=dict(boxstyle='round,pad=.65',fc='#e5f0f5',ec='#167d9a'))
 for a,b in [((.26,.75),(.37,.75)),((.61,.75),(.72,.75)),((.84,.60),(.84,.42)),((.72,.25),(.61,.25)),((.37,.25),(.26,.25))]:ax.annotate('',xy=b,xytext=a,arrowprops=dict(arrowstyle='->',color='#435166',lw=1.5))
 fig.savefig(E/'workflow.png',dpi=180,bbox_inches='tight');plt.close(fig)
 d=pd.read_csv(B/'features_and_labels.csv');fig,axs=plt.subplots(1,2,figsize=(8,3.5),layout='constrained');groups=['wd_candidate','low_pwd_control','catalogue_cv'];labels=['WD candidates','Low-Pwd controls','Catalogue CVs'];colors=['#167d9a','#ba6a24','#7556a5'];counts=d.group.value_counts().reindex(groups)
 axs[0].bar(labels,counts,color=colors);axs[0].set(ylabel='Sources',title='Supplementary benchmark sample',ylim=(0,290));axs[0].tick_params(axis='x',labelrotation=15)
 for i,n in enumerate(counts):axs[0].text(i,n+4,str(n),ha='center')
 for g,c,label in zip(groups,colors,labels):
  a=d[d.group==g][[f'f{i:02}' for i in range(41)]].to_numpy();a=a/np.linalg.norm(a,axis=1)[:,None];axs[1].plot(range(400,801,10),np.median(a,axis=0),color=c,label=label)
 axs[1].set(xlabel='Wavelength (nm)',ylabel='L2-normalized flux',title='Median sampled spectral shape');axs[1].legend(fontsize=7);fig.savefig(B/'sample_overview.png',dpi=180);plt.close(fig)
if __name__=='__main__':main()
