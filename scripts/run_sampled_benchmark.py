"""Controlled supplementary classification and training-positive scarcity study.
Uses 41 MC-sampled flux bins, NOT the original 110 coefficients.
"""
from pathlib import Path
import json,time,platform,importlib.metadata
import numpy as np,pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from sklearn.preprocessing import FunctionTransformer,StandardScaler
from sklearn.pipeline import Pipeline
from sklearn.base import BaseEstimator,TransformerMixin
from sklearn.decomposition import PCA
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import StratifiedKFold
from sklearn.metrics import precision_score,recall_score,f1_score,roc_auc_score,average_precision_score,confusion_matrix,precision_recall_curve,roc_curve
from umap import UMAP
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'results/sampled_benchmark'
COLORS={'raw_sampled':'#167d9a','pca':'#ba6a24','umap':'#7556a5'}
def stable_l2(X):
 # Physical fluxes are far below machine epsilon in SI units. Do not use
 # a near-zero tolerance that treats these valid spectra as zero vectors.
 norms=np.linalg.norm(X,axis=1,keepdims=True)
 if not np.isfinite(norms).all() or (norms<=0).any():raise ValueError('Invalid spectrum norm')
 return X/norms

class UnsupervisedUMAP(BaseEstimator, TransformerMixin):
 """Explicitly ignore y; sklearn Pipeline otherwise forwards labels to UMAP."""
 def __init__(self,n_components=10,random_state=42):
  self.n_components=n_components;self.random_state=random_state
 def fit(self,X,y=None):
  self.mapper_=UMAP(n_components=self.n_components,n_neighbors=15,min_dist=.1,n_epochs=200,random_state=self.random_state,n_jobs=1)
  self.mapper_.fit(X)  # Intentionally never forward y.
  assert not self.mapper_._supervised
  return self
 def transform(self,X):return self.mapper_.transform(X)
 def fit_transform(self,X,y=None,**fit_params):
  self.fit(X)  # Intentionally ignore sklearn's forwarded training labels.
  return self.mapper_.embedding_

def model(name):
 steps=[('normalize',FunctionTransformer(stable_l2,validate=True)),('scale',StandardScaler())]
 if name=='pca':steps.append(('representation',PCA(n_components=10,random_state=42)))
 if name=='umap':steps.append(('representation',UnsupervisedUMAP(n_components=10,random_state=42)))
 steps.append(('classifier',RandomForestClassifier(n_estimators=200,class_weight='balanced',random_state=42,n_jobs=2)))
 return Pipeline(steps)
def scores(y,p):
 z=(p>=.5).astype(int);tn,fp,fn,tp=confusion_matrix(y,z,labels=[0,1]).ravel()
 return dict(precision=precision_score(y,z,zero_division=0),recall=recall_score(y,z,zero_division=0),f1=f1_score(y,z,zero_division=0),roc_auc=roc_auc_score(y,p),average_precision=average_precision_score(y,p),tn=int(tn),fp=int(fp),fn=int(fn),tp=int(tp))
def main():
 source=pd.read_csv(OUT/'features_and_labels.csv',dtype={'source_id':str})
 assert not source.source_id.duplicated().any()
 folds=[];predictions=[];checks=[]
 tasks={'stage1_wd_proxy':['wd_candidate','low_pwd_control'],'stage2_cv_benchmark':['catalogue_cv','wd_candidate']}
 for task,groups in tasks.items():
  data=source[source.group.isin(groups)].reset_index(drop=True);X=data[[f'f{i:02}' for i in range(41)]].to_numpy();y=(data.group==groups[0]).astype(int).to_numpy()
  assert np.isfinite(X).all() and np.linalg.norm(X,axis=1).min()>0
  assert np.allclose(np.linalg.norm(stable_l2(X),axis=1),1.0)
  split=list(StratifiedKFold(5,shuffle=True,random_state=42).split(X,y));seen=[]
  for fold,(train,test) in enumerate(split,1):
   assert set(data.source_id.iloc[train]).isdisjoint(data.source_id.iloc[test]);seen.extend(test.tolist())
   fractions=[1.] if task.startswith('stage1') else [1.,.5,.25]
   pos=train[y[train]==1];neg=train[y[train]==0];order=np.random.default_rng(42+fold).permutation(pos)
   for fraction in fractions:
    use=np.r_[order[:max(2,int(np.floor(len(pos)*fraction)))],neg];assert not set(use)&set(test)
    for name in COLORS:
     start=time.perf_counter();pipe=model(name);pipe.fit(X[use],y[use]);prob=pipe.predict_proba(X[test])[:,1]
     assert pipe.named_steps['scale'].n_samples_seen_==len(use)
     folds.append(dict(task=task,fold=fold,representation=name,positive_training_fraction=fraction,train_positive=int(y[use].sum()),train_negative=int((y[use]==0).sum()),test_positive=int(y[test].sum()),test_negative=int((y[test]==0).sum()),seconds=time.perf_counter()-start,**scores(y[test],prob)))
     for idx,p in zip(test,prob):predictions.append(dict(task=task,fold=fold,representation=name,positive_training_fraction=fraction,source_id=data.source_id.iloc[idx],label=int(y[idx]),probability=float(p)))
     pd.DataFrame(folds).to_csv(OUT/'fold_metrics.csv',index=False);pd.DataFrame(predictions).to_csv(OUT/'heldout_predictions.csv',index=False)
     print(task,'fold',fold,'fraction',fraction,name,'F1',round(folds[-1]['f1'],3),flush=True)
  assert sorted(seen)==list(range(len(data)));checks.append({'task':task,'sources':len(data),'positive':int(y.sum()),'negative':int((y==0).sum()),'each_source_tested_once':True,'train_test_disjoint':True,'scaler_training_sample_count_verified':True,'row_normalization_verified':True,'umap_fit_receives_no_labels_verified':True})
 result=pd.DataFrame(folds);pred=pd.DataFrame(predictions)
 metrics=['precision','recall','f1','roc_auc','average_precision']
 summary=result.groupby(['task','representation','positive_training_fraction'])[metrics].agg(['mean','std']);summary.to_csv(OUT/'summary_metrics.csv')
 pooled=[]
 for (task,name,frac),g in pred.groupby(['task','representation','positive_training_fraction']):pooled.append(dict(task=task,representation=name,positive_training_fraction=frac,**scores(g.label.to_numpy(),g.probability.to_numpy())))
 pd.DataFrame(pooled).to_csv(OUT/'pooled_metrics.csv',index=False)
 for task in tasks:
  g=pred[(pred.task==task)&(pred.positive_training_fraction==1)]
  fig,axs=plt.subplots(1,2,figsize=(8,3.4),layout='constrained')
  for name,col in COLORS.items():
   q=g[g.representation==name];pr,re,_=precision_recall_curve(q.label,q.probability);fpr,tpr,_=roc_curve(q.label,q.probability);axs[0].plot(re,pr,label=name,color=col);axs[1].plot(fpr,tpr,label=name,color=col)
  for ax,title,x,ylabel in [(axs[0],'Precision-recall','Recall','Precision'),(axs[1],'ROC','False positive rate','True positive rate')]:ax.set(title=title,xlabel=x,ylabel=ylabel,xlim=(0,1),ylim=(0,1.04));ax.legend(fontsize=8);ax.grid(alpha=.2)
  fig.savefig(OUT/f'{task}_curves.png',dpi=180);plt.close(fig)
  fig,axs=plt.subplots(1,3,figsize=(9,3),layout='constrained')
  for ax,(name,col) in zip(axs,COLORS.items()):
   q=g[g.representation==name];cm=confusion_matrix(q.label,q.probability>=.5,labels=[0,1]);ax.imshow(cm,cmap='Blues');ax.set(title=name,xlabel='Predicted',ylabel='Actual',xticks=[0,1],yticks=[0,1])
   for a in range(2):
    for b in range(2):ax.text(b,a,str(cm[a,b]),ha='center',va='center',color='white' if cm[a,b]>cm.max()/2 else 'black')
  fig.savefig(OUT/f'{task}_confusion.png',dpi=180);plt.close(fig)
 scarcity=result[result.task=='stage2_cv_benchmark'];fig,ax=plt.subplots(figsize=(6,3.4),layout='constrained')
 for name,col in COLORS.items():
  q=scarcity[scarcity.representation==name].groupby('positive_training_fraction').recall.agg(['mean','std']);ax.errorbar(q.index,q['mean'],yerr=q['std'],marker='o',capsize=3,label=name,color=col)
 ax.set(xlabel='Fraction of training CV examples retained',ylabel='CV recall (fold mean +/- SD)',ylim=(0,1.05),title='Training-positive scarcity; test folds held fixed');ax.legend();ax.grid(alpha=.2);fig.savefig(OUT/'training_scarcity.png',dpi=180);plt.close(fig)
 (OUT/'validation_checks.json').write_text(json.dumps(checks,indent=2))
 (OUT/'experiment_config.json').write_text(json.dumps({'feature_basis':'41 MC-sampled flux bins, 400-800 nm; not raw XP coefficients','normalization':'Per-source L2 then training-fold StandardScaler','folds':5,'split_seed':42,'classifier':'RandomForestClassifier','trees':200,'class_weight':'balanced','threshold':.5,'components':10,'umap_neighbors':15,'umap_min_dist':.1,'umap_epochs':200,'umap_supervised':False,'training_positive_fractions':[1,.5,.25],'scarcity_test_distribution':'Unchanged within each fold; this is training scarcity, not a population prevalence experiment','metrics':'Fold mean and sample SD; average precision, not trapezoidal PR-AUC','packages':{k:importlib.metadata.version(k) for k in ['numpy','pandas','scikit-learn','umap-learn']}},indent=2))
 print(summary.to_string(),flush=True)
if __name__=='__main__':main()
