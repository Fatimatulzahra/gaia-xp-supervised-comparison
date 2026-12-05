"""Retrieve published catalogue labels and Gaia metadata; preserve responses."""
from pathlib import Path
import io,json,urllib.request,urllib.parse,time
from datetime import datetime,timezone
import pandas as pd
ROOT=Path(__file__).resolve().parents[1];CAT=ROOT/'data/catalogues';CAT.mkdir(parents=True,exist_ok=True)
BASE='https://vizier.cfa.harvard.edu/viz-bin/asu-tsv?'
def catalogue(filename,params):
 path=CAT/filename
 if not path.exists():
  with urllib.request.urlopen(BASE+urllib.parse.urlencode(params),timeout=60) as r:path.write_bytes(r.read())
 lines=[s for s in path.read_text().splitlines() if s and not s.startswith('#')]
 if len(lines)<4:raise ValueError(f'Empty response: {filename}')
 return pd.read_csv(io.StringIO('\n'.join([lines[0]]+lines[3:])),sep='\t',dtype=str).apply(lambda c:c.str.strip())
def metadata(ids,path):
 if path.exists():return pd.read_csv(path,dtype={'source_id':str})
 tables=[]
 for i in range(0,len(ids),100):
  chunk=ids[i:i+100]
  query='SELECT source_id,ra,dec,parallax,phot_g_mean_mag,bp_rp,has_xp_continuous FROM gaiadr3.gaia_source WHERE source_id IN ('+','.join(chunk)+')'
  params={'REQUEST':'doQuery','LANG':'ADQL','FORMAT':'csv','QUERY':query}
  url='https://gea.esac.esa.int/tap-server/tap/sync?'+urllib.parse.urlencode(params)
  cache=path.with_name(path.stem+f'_batch_{i}.csv')
  if cache.exists():raw=cache.read_text()
  else:
   for attempt in range(3):
    try:
     with urllib.request.urlopen(url,timeout=90) as r:raw=r.read().decode()
     cache.write_text(raw);break
    except Exception:
     if attempt==2:raise
     time.sleep(2*(attempt+1))
  tables.append(pd.read_csv(io.StringIO(raw),dtype={'source_id':str}));print('Metadata',path.name,i+len(chunk),flush=True)
 result=pd.concat(tables,ignore_index=True);result.to_csv(path,index=False);return result

def main():
 cv=catalogue('inight_2023_cv.tsv',{'-source':'J/MNRAS/524/4867/tablea1','-out.all':'','-out.max':'unlimited'})
 cv=cv[cv.GaiaEDR3.str.fullmatch(r'\d+',na=False)].copy()
 # Exclude tentative subtype labels and pre-polars, which need not be accreting.
 cv=cv[~cv.VType.str.contains(':',regex=False)&~cv.VType.str.contains('PREP',regex=False)].copy()
 cv=cv.rename(columns={'GaiaEDR3':'source_id'})
 cm=metadata(cv.source_id.tolist(),CAT/'cv_gaia_metadata.csv')
 cv=cv.merge(cm,on='source_id',validate='one_to_one')
 cv=cv[cv.has_xp_continuous.astype(str).str.lower().eq('true')]
 cv['label_source']='Inight et al. 2023, J/MNRAS/524/4867/tablea1; non-tentative, PREP excluded'
 cv.to_csv(CAT/'cv_xp_sources.csv',index=False)
 controls=catalogue('gentile_fusillo_2021_controls.tsv',{'-source':'J/MNRAS/508/3877/maincat','-out':'GaiaEDR3,Pwd,Plx,RA_ICRS,DE_ICRS','Plx':'>5','Pwd':'<0.1','-out.max':'1000'})
 controls=controls.rename(columns={'GaiaEDR3':'source_id'})
 gm=metadata(controls.source_id.tolist(),CAT/'control_gaia_metadata.csv')
 controls=controls.merge(gm,on='source_id',validate='one_to_one')
 controls=controls[controls.has_xp_continuous.astype(str).str.lower().eq('true')].sample(frac=1,random_state=42).head(250)
 controls['label_source']='Gentile Fusillo et al. 2021; Pwd < 0.1; probability-derived control'
 controls.to_csv(CAT/'control_xp_sources.csv',index=False)
 print('Available CV XP:',len(cv),'controls:',len(controls),flush=True)
 manifest={'retrieved_utc':datetime.now(timezone.utc).isoformat(),'cv_count':len(cv),'control_count':len(controls),'cv_catalogue':'J/MNRAS/524/4867/tablea1','wd_catalogue':'J/MNRAS/508/3877/maincat','cv_exclusions':'Tentative subtype (colon) and PREP excluded','control_selection':'First 1000 catalogue rows with Plx > 5 and Pwd < 0.1, then XP availability; randomized up to 250; convenience sample, not population representative','id_matching':'Exact EDR3/DR3 source_id; EDR3 and DR3 share source list'}
 (CAT/'acquisition_provenance.json').write_text(json.dumps(manifest,indent=2))
if __name__=='__main__':main()
