"""Join original Gaia source IDs to published WD probabilities; never label unmatched negative."""
from pathlib import Path
import json
import pandas as pd
from acquire_catalogues import catalogue
ROOT=Path(__file__).resolve().parents[1]
def main():
 cat=catalogue('gentile_fusillo_2021_nearby.tsv',{'-source':'J/MNRAS/508/3877/maincat','-out':'GaiaEDR3,Pwd,Plx,RA_ICRS,DE_ICRS','Plx':'>20','-out.max':'unlimited'})
 cat['source_id']=cat.GaiaEDR3.str.strip()
 for col in ['Pwd','Plx','RA_ICRS','DE_ICRS']:cat[col]=pd.to_numeric(cat[col],errors='coerce')
 manifest=pd.read_csv(ROOT/'results/source_manifest.csv',dtype={'source_id':str})
 result=manifest.merge(cat,on='source_id',how='left',validate='one_to_one')
 result['label_status']='unmatched';result.loc[result.Pwd.notna(),'label_status']='intermediate_probability';result.loc[result.Pwd>=.9,'label_status']='high_probability_wd';result.loc[result.Pwd<.1,'label_status']='low_probability_control'
 result.to_csv(ROOT/'results/catalogue_matches.csv',index=False)
 cv=ROOT/'data/catalogues/cv_xp_sources.csv'
 summary={'original_sources':len(result),'catalogue_matches':int(result.Pwd.notna().sum()),'high_probability_wd':int((result.Pwd>=.9).sum()),'low_probability_control':int((result.Pwd<.1).sum()),'intermediate_probability':int(((result.Pwd>=.1)&(result.Pwd<.9)).sum()),'unmatched':int(result.Pwd.isna().sum()),'published_cv_with_xp':len(pd.read_csv(cv)) if cv.exists() else None,'notes':'Probability thresholds are project choices, not spectroscopic confirmation. Unmatched are never assigned negative labels.'}
 (ROOT/'results/label_summary.json').write_text(json.dumps(summary,indent=2));print(json.dumps(summary,indent=2))
if __name__=='__main__':main()
