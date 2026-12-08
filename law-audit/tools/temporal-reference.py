"""Evaluate an explicit path against contemporaneous official revision inventories.
Never silently substitute a downloaded older revision for a missing effective one.
Same-day revisions can establish a path-level result only if all are available and agree.
"""
import json,importlib.util,sys
from pathlib import Path
s=importlib.util.spec_from_file_location('diff',Path(__file__).with_name('revision-diff.py'))
d=importlib.util.module_from_spec(s);s.loader.exec_module(d)
def effective(rows,day):
    eligible=[r for r in rows if r.get('amendment_enforcement_date') and r['amendment_enforcement_date']<=day]
    if not eligible:return []
    last=max(r['amendment_enforcement_date'] for r in eligible)
    return [r['law_revision_id'] for r in eligible if r['amendment_enforcement_date']==last]
def inspect(rows,day,available,path):
    ids=effective(rows,day)
    if not ids:return {'status':'unknown','revisionIds':ids}
    missing=[rid for rid in ids if rid not in available]
    if missing:return {'status':'missing-xml','revisionIds':ids,'missingRevisionIds':missing}
    observations=[]
    for rid in ids:
        idx=d.inventory(available[rid])
        hits=[v for (scope,p),v in idx.items() if scope[0]=='MainProvision' and p==path]
        status='present' if len(hits)==1 and len(hits[0])==1 else 'absent' if not hits else 'ambiguous'
        observations.append((status,hits))
    if any(x!=observations[0] for x in observations[1:]):
        return {'status':'ambiguous','revisionIds':ids}
    status,hits=observations[0]
    return {'status':status,'revisionIds':ids,'text':hits,'sameDayConsensus':len(ids)>1}
def timeline(source_rows,target_rows,source_files,target_files,source_path,target_path,literal,as_of):
    days=sorted({r['amendment_enforcement_date'] for r in source_rows+target_rows if r.get('amendment_enforcement_date') and r['amendment_enforcement_date']<=as_of})
    out=[]
    for day in days:
        a=inspect(source_rows,day,source_files,source_path); b=inspect(target_rows,day,target_files,target_path)
        if a['status']=='present': source='cites' if literal in a['text'][0][0] else 'no-literal'
        else: source=a['status']
        out.append({'day':day,'sourceStatus':source,'source':a,'target':b})
    return out
if __name__=='__main__':
    def load(lid):
        rows=json.load(open(f'candidate-{lid}-revisions.json'))
        return rows,{j['revision_info']['law_revision_id']:j for p in Path('.').glob(f'candidate-{lid}_*.json') for j in [json.load(p.open())]}
    a,af=load('502M60000800091'); b,bf=load('327AC1000000180')
    rows=timeline(a,b,af,bf,(('Article','12'),('Paragraph','1')),(('Article','47_8'),('Paragraph','1'),('Item','1')),'第四十七条の八','2026-12-08')
    Path('output/temporal-reference.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2))
    print([(r['day'],r['target']['status']) for r in rows])
