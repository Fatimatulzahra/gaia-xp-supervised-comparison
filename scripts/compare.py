"""Run only after supplying independently sourced binary labels with provenance."""
from pathlib import Path
import argparse,json
import numpy as np
import pandas as pd
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.decomposition import PCA
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import StratifiedKFold
from sklearn.metrics import precision_score,recall_score,f1_score,roc_auc_score,average_precision_score,confusion_matrix
from run_sampled_benchmark import UnsupervisedUMAP

def main(labels_path):
 root=Path(__file__).resolve().parents[1];out=root/'results'
 features=pd.read_csv(out/'coefficients.csv',dtype={'source_id':str})
 labels=pd.read_csv(labels_path,dtype={'source_id':str})
 required={'source_id','label','label_source'}
 if not required.issubset(labels.columns):raise ValueError(f'Labels must include {required}')
 if labels.source_id.duplicated().any():raise ValueError('Duplicate label IDs')
 if labels.label_source.isna().any() or labels.label_source.str.strip().eq('').any():raise ValueError('Label provenance missing')
 if not set(labels.label.unique()) <= {0,1}:raise ValueError('Labels must be 0 or 1')
 data=features.merge(labels,on='source_id',validate='one_to_one')
 if data.label.nunique()!=2 or data.label.value_counts().min()<10:raise ValueError('Need both classes and at least ten labeled sources per class for 5-fold CV')
 X=data[[f'{b}_{i:02}' for b in ['bp','rp'] for i in range(55)]].to_numpy();y=data.label.to_numpy()
 splits=list(StratifiedKFold(5,shuffle=True,random_state=42).split(X,y));records=[];predictions=[]
 for name in ['raw','pca','umap']:
  for fold,(train,test) in enumerate(splits,1):
   steps=[('scale',StandardScaler())]
   if name=='pca':steps.append(('representation',PCA(n_components=min(10,len(train),110),random_state=42)))
   if name=='umap':steps.append(('representation',UnsupervisedUMAP(n_components=10,random_state=42)))
   steps.append(('classifier',RandomForestClassifier(n_estimators=300,class_weight='balanced',random_state=42,n_jobs=-1)))
   model=Pipeline(steps);model.fit(X[train],y[train]);prob=model.predict_proba(X[test])[:,1];pred=(prob>=.5).astype(int)
   tn,fp,fn,tp=confusion_matrix(y[test],pred,labels=[0,1]).ravel()
   records.append(dict(representation=name,fold=fold,precision=precision_score(y[test],pred,zero_division=0),recall=recall_score(y[test],pred,zero_division=0),f1=f1_score(y[test],pred,zero_division=0),roc_auc=roc_auc_score(y[test],prob),average_precision=average_precision_score(y[test],prob),tn=int(tn),fp=int(fp),fn=int(fn),tp=int(tp)))
   predictions.extend(dict(source_id=data.source_id.iloc[i],representation=name,fold=fold,label=int(y[i]),probability=float(p)) for i,p in zip(test,prob))
 pd.DataFrame(records).to_csv(out/'comparison_folds.csv',index=False);pd.DataFrame(predictions).to_csv(out/'heldout_predictions.csv',index=False)
 print(pd.DataFrame(records).groupby('representation')[['precision','recall','f1','roc_auc','average_precision']].mean())
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--labels',required=True);main(p.parse_args().labels)
