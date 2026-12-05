"""Resume original-coefficient retrieval from Gaia DR3 DataLink.
Public services may be unavailable. Failures are logged, never fabricated.
"""
from pathlib import Path
import argparse,io,zipfile,time,urllib.request,urllib.parse
import pandas as pd
from astropy.io.votable import parse,from_table,writeto
ROOT=Path(__file__).resolve().parents[1]
def main(limit=None):
 out=ROOT/'data/raw/additional_xp';out.mkdir(parents=True,exist_ok=True);cat=ROOT/'data/catalogues'
 frames=[pd.read_csv(cat/n,dtype={'source_id':str}) for n in ['cv_xp_sources.csv','control_xp_sources.csv'] if (cat/n).exists()]
 if not frames:raise ValueError('Run acquire_catalogues.py first')
 ids=sorted(set(pd.concat(frames).source_id));ids=ids[:limit] if limit else ids;issues=[]
 for i in range(0,len(ids),25):
  batch=[s for s in ids[i:i+25] if not (out/f'XP_CONTINUOUS-Gaia DR3 {s}.xml').exists()]
  if not batch:continue
  params={'ID':','.join(batch),'RELEASE':'Gaia DR3','DATA_STRUCTURE':'INDIVIDUAL','FORMAT':'votable_plain','RETRIEVAL_TYPE':'XP_CONTINUOUS','USE_ZIP_ALWAYS':'true'}
  url='https://gea.esac.esa.int/data-server/data?'+urllib.parse.urlencode(params)
  try:
   for attempt in range(3):
    try:
     with urllib.request.urlopen(url,timeout=60) as response:payload=response.read()
     break
    except Exception:
     if attempt==2:raise
     time.sleep(2*(attempt+1))
   archive=zipfile.ZipFile(io.BytesIO(payload))
   for name in archive.namelist():
    if not name.lower().endswith('.xml'):continue
    vot=parse(io.BytesIO(archive.read(name)))
    for element in vot.iter_tables():
     t=element.to_table()
     if 'source_id' not in t.colnames:continue
     for row in t:
      sid=str(int(row['source_id']));single=t[t['source_id']==row['source_id']]
      writeto(from_table(single),str(out/f'XP_CONTINUOUS-Gaia DR3 {sid}.xml'),tabledata_format='tabledata')
   issues.extend({'source_id':s,'error':'No spectrum returned'} for s in batch if not (out/f'XP_CONTINUOUS-Gaia DR3 {s}.xml').exists())
  except Exception as e:issues.extend({'source_id':s,'error':str(e)} for s in batch)
  print('Batch finished',i,'files now',len(list(out.glob('*.xml'))),flush=True)
 pd.DataFrame(issues,columns=['source_id','error']).to_csv(ROOT/'results/download_issues.csv',index=False)
 print('Retrieval failures:',len(issues))
if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('--limit',type=int);args=ap.parse_args();main(args.limit)
