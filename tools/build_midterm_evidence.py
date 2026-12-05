"""Reproduce A5 toy checks and extract prior-research figures, without running old notebooks."""
from pathlib import Path
import json,base64
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from sklearn.preprocessing import StandardScaler
from sklearn.decomposition import PCA
from sklearn.metrics import precision_score,recall_score,f1_score,accuracy_score
ROOT=Path(__file__).resolve().parents[1];E=ROOT/'evidence';E.mkdir(exist_ok=True)
def main():
 rng=np.random.default_rng(42);X=rng.normal(size=(120,12));pca=PCA(n_components=3,random_state=42);Z=pca.fit_transform(StandardScaler().fit_transform(X))
 y=np.r_[np.ones(10),np.zeros(190)];pred=np.zeros(200)
 m={'accuracy':accuracy_score(y,pred),'precision':precision_score(y,pred,zero_division=0),'recall':recall_score(y,pred),'f1':f1_score(y,pred)}
 (E/'midterm_verification.json').write_text(json.dumps({'purpose':'Reproduced toy checks for revised A5; not scientific results','input_shape':list(X.shape),'pca_shape':list(Z.shape),'variance_ratios':pca.explained_variance_ratio_.tolist(),'all_negative_metrics':m},indent=2))
 fig,ax=plt.subplots(figsize=(6.4,3),layout='constrained');ax.bar(list(m),list(m.values()),color=['#607d8b','#138a9e','#138a9e','#138a9e']);ax.set(ylim=(0,1.1),ylabel='Score',title='Toy check: 10 positives, 190 negatives; predict all negative')
 for i,v in enumerate(m.values()):ax.text(i,v+.025,f'{v:.2f}',ha='center')
 fig.savefig(E/'midterm_metrics.png',dpi=180);plt.close(fig)
 prior=ROOT/'provenance/prior_research/gaia_wd_testdata.ipynb'
 n=json.loads(prior.read_text())
 for i,name in [(9,'prior_research_selection'),(27,'prior_research_pca')]:
  for o in n['cells'][i].get('outputs',[]):
   if 'image/png' in o.get('data',{}):
    b=o['data']['image/png'];b=''.join(b) if isinstance(b,list) else b;(E/f'{name}.png').write_bytes(base64.b64decode(b))
 print('Toy checks and prior-research figures reproduced; no old notebook code executed.')
if __name__=='__main__':main()
