"""Unlabeled representation diagnostics; these are not classifier results."""
from pathlib import Path
import json
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from sklearn.preprocessing import StandardScaler
from sklearn.decomposition import PCA
from umap import UMAP
root=Path(__file__).resolve().parents[1];out=root/'results'
X=np.load(out/'coefficients.npy')
Z=StandardScaler().fit_transform(X)
pca=PCA(n_components=10,random_state=42);P=pca.fit_transform(Z)
U=UMAP(n_components=2,n_neighbors=15,min_dist=0.1,random_state=42,n_jobs=1).fit_transform(Z)
assert np.isfinite(P).all() and np.isfinite(U).all()
np.save(out/'pca_diagnostic.npy',P);np.save(out/'umap_diagnostic.npy',U)
info={'sources':len(X),'raw_features':X.shape[1],'pca_components':10,'pca_first_3_variance':float(pca.explained_variance_ratio_[:3].sum()),'pca_first_10_variance':float(pca.explained_variance_ratio_.sum()),'pca_variance_ratios':pca.explained_variance_ratio_.tolist(),'umap_dimensions':2,'random_seed':42,'purpose':'Full-sample unlabeled diagnostics only. Refit transformations within training folds for supervised evaluation.'}
(out/'representation_summary.json').write_text(json.dumps(info,indent=2))
fig,axs=plt.subplots(1,2,figsize=(9,3.5),layout='constrained')
for ax,V,title in zip(axs,[P,U],['PCA: first two components','UMAP: two dimensions']):
 ax.scatter(V[:,0],V[:,1],s=5,alpha=.55,c='#167d9a');ax.set_title(title);ax.set_xlabel('Component 1');ax.set_ylabel('Component 2')
fig.suptitle('2,003 unlabeled Gaia XP sources - exploratory diagnostics',fontsize=11)
fig.savefig(out/'representations.png',dpi=180);plt.close(fig)
fig,ax=plt.subplots(figsize=(6,3),layout='constrained');ax.plot(range(1,11),np.cumsum(pca.explained_variance_ratio_),'o-',color='#167d9a');ax.set(xlabel='Number of principal components',ylabel='Cumulative explained variance',ylim=(0,1),title='PCA diagnostic on standardized XP coefficients');ax.grid(alpha=.2);fig.savefig(out/'pca_variance.png',dpi=180);plt.close(fig)
print(json.dumps(info,indent=2))
