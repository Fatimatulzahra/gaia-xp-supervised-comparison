"""Audit original Gaia XP VOTable XML files without modifying them."""
from pathlib import Path
import argparse, json, xml.etree.ElementTree as ET
import numpy as np
import pandas as pd

def run(folder, output):
    folder, output = Path(folder), Path(output)
    files = sorted(folder.glob('*.xml'))
    if not files: raise ValueError(f'No XML files in {folder}')
    output.mkdir(parents=True, exist_ok=True)
    records, vectors, issues, seen = [], [], [], set()
    for p in files:
        try:
            root = ET.parse(p).getroot()
            fields = [e.attrib['name'] for e in root.iter() if e.tag.split('}')[-1] == 'FIELD']
            rows = [e for e in root.iter() if e.tag.split('}')[-1] == 'TR']
            if len(rows) != 1: raise ValueError(f'Expected one row, found {len(rows)}')
            d = dict(zip(fields, [e.text for e in rows[0]]))
            sid = str(int(d['source_id']))
            if sid in seen: raise ValueError('Duplicate source_id')
            arrays = {k: np.array([float(t) for t in d[k].split()]) for k in ['bp_coefficients','rp_coefficients','bp_coefficient_errors','rp_coefficient_errors']}
            for k, a in arrays.items():
                if len(a) != 55 or not np.isfinite(a).all(): raise ValueError(f'Invalid {k}')
            if any((arrays[k] < 0).any() for k in ['bp_coefficient_errors','rp_coefficient_errors']): raise ValueError('Negative uncertainty')
            seen.add(sid)
            vectors.append(np.r_[arrays['bp_coefficients'], arrays['rp_coefficients']])
            records.append({'source_id':sid,'filename':p.name,'bp_n_relevant_bases':int(d['bp_n_relevant_bases']),'rp_n_relevant_bases':int(d['rp_n_relevant_bases'])})
        except Exception as e: issues.append({'filename':p.name,'issue':str(e)})
    X = np.asarray(vectors).reshape(-1,110)
    meta = pd.DataFrame(records)
    meta.to_csv(output/'source_manifest.csv',index=False)
    pd.DataFrame(issues,columns=['filename','issue']).to_csv(output/'audit_issues.csv',index=False)
    np.save(output/'coefficients.npy',X)
    features=pd.DataFrame(X,columns=[f'{band}_{i:02}' for band in ['bp','rp'] for i in range(55)])
    features.insert(0,'source_id',meta['source_id'])
    features.to_csv(output/'coefficients.csv',index=False)
    summary={'files_found':len(files),'valid_sources':len(records),'issues':len(issues),'feature_matrix_shape':list(X.shape),'labels_supplied':False}
    (output/'audit_summary.json').write_text(json.dumps(summary,indent=2))
    print(json.dumps(summary,indent=2))
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--input',required=True);ap.add_argument('--output',default='results');a=ap.parse_args();run(a.input,a.output)
