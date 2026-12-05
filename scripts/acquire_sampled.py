"""Supplementary sampled-spectrum benchmark when raw XP retrieval is unavailable.
This is a 41-bin MC-sampled spectrum benchmark, NOT raw XP coefficients.
"""
from pathlib import Path
import io,json,urllib.request,urllib.parse,ast,time
import numpy as np,pandas as pd
from acquire_catalogues import catalogue
ROOT=Path(__file__).resolve().parents[1];CAT=ROOT/'data/catalogues';OUT=ROOT/'results/sampled_benchmark';OUT.mkdir(parents=True,exist_ok=True)
def main():
 wd=pd.read_csv(ROOT/'results/catalogue_matches.csv',dtype={'source_id':str})
 allcv=catalogue('inight_2023_cv.tsv',{'-source':'J/MNRAS/524/4867/tablea1','-out.all':'','-out.max':'unlimited'})
 excluded=set(allcv.GaiaEDR3.str.strip())
 wd=wd[(wd.Pwd>=.9)&~wd.source_id.isin(excluded)].sample(n=250,random_state=42).copy()
 wd['group']='wd_candidate';wd['label_source']='Gentile Fusillo 2021 Pwd >= 0.90; no match in Inight 2023 catalogue, not confirmed non-accreting'
 cv=pd.read_csv(CAT/'cv_xp_sources.csv',dtype={'source_id':str});cv['group']='catalogue_cv'
 ctrl=pd.read_csv(CAT/'control_xp_sources.csv',dtype={'source_id':str});ctrl=ctrl[~ctrl.source_id.isin(excluded)];ctrl['group']='low_pwd_control'
 selected=pd.concat([wd[['source_id','group','label_source']],cv[['source_id','group','label_source']],ctrl[['source_id','group','label_source']]],ignore_index=True)
 if selected.source_id.duplicated().any():raise ValueError('Duplicate selected IDs')
 selected.to_csv(OUT/'requested_sources.csv',index=False)
 ids=selected.source_id.tolist();rows=[]
 for i in range(0,len(ids),100):
  cache=OUT/f'query_batch_{i}.csv'
  if not cache.exists():
   q='SELECT source_id,flux,flux_error FROM gdr3spec.spectra WHERE source_id IN ('+','.join(ids[i:i+100])+')'
   u='https://dc.zah.uni-heidelberg.de/tap/sync?'+urllib.parse.urlencode({'REQUEST':'doQuery','LANG':'ADQL','FORMAT':'csv','QUERY':q})
   for attempt in range(3):
    try:
     with urllib.request.urlopen(u,timeout=60) as r:b=r.read().decode()
     if 'source_id,flux,flux_error' not in b:raise ValueError('Unexpected TAP response')
     cache.write_text(b);break
    except Exception:
     if attempt==2:raise
     time.sleep(2)
  raw=cache.read_text();start=raw.index('source_id,flux,flux_error');tab=pd.read_csv(io.StringIO(raw[start:]),dtype={'source_id':str})
  for _,row in tab.iterrows():
   flux=np.array(ast.literal_eval(row.flux),float);error=np.array(ast.literal_eval(row.flux_error),float)
   if flux.shape==(41,) and error.shape==(41,) and np.isfinite(flux).all() and np.isfinite(error).all() and np.linalg.norm(flux)>0:
    rows.append({'source_id':row.source_id,**{f'f{j:02}':float(v) for j,v in enumerate(flux)}})
  print('Sampled spectra fetched',i+len(ids[i:i+100]),'valid',len(rows),flush=True)
 features=pd.DataFrame(rows).merge(selected,on='source_id',validate='one_to_one')
 features.to_csv(OUT/'features_and_labels.csv',index=False)
 selected[~selected.source_id.isin(features.source_id)].to_csv(OUT/'missing_spectra.csv',index=False)
 info={'requested':len(selected),'valid':len(features),'groups':features.group.value_counts().to_dict(),'grid_nm':list(range(400,801,10)),'representation':'41 MC-sampled flux bins; not raw XP coefficients','service':'https://dc.zah.uni-heidelberg.de/tap/sync','table':'gdr3spec.spectra','source_description':'Demleitner and Andrae Gaia DR3 MC sampled XP spectra, DOI 10.21938/W:hWbPah3wBabuqewQULTA','selection':'Convenience sample; 250 nearby high-Pwd candidates seed 42; up to 250 available low-Pwd controls from first 1000 catalogue query rows; all 73 non-tentative non-PREP CVs with XP flag','limitations':'Catalogue probabilities are proxy labels. Candidate WD controls are not proven non-accreting. Different catalogue and distance selections create domain shift. No population discovery claim.'}
 (OUT/'data_summary.json').write_text(json.dumps(info,indent=2));print(json.dumps(info,indent=2),flush=True)
if __name__=='__main__':main()
