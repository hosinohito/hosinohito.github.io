import importlib.util,json,collections
from pathlib import Path
s=importlib.util.spec_from_file_location('temporal',Path(__file__).with_name('temporal-reference.py')); t=importlib.util.module_from_spec(s);s.loader.exec_module(t)
def load(lid):
    rows=json.load(open(f'candidate-{lid}-revisions.json'))
    return rows,{j['revision_info']['law_revision_id']:j for p in Path('.').glob(f'candidate-{lid}_*.json') for j in [json.load(p.open())]}
cases=[
 ('道路法','502M60000800091','327AC1000000180',[('Article','12'),('Paragraph','1')],[('Article','47_8'),('Paragraph','1'),('Item','1')],'第四十七条の八'),
 ('雇用保険法','341M50002000023','349AC0000000116',[('Article','6_2'),('Paragraph','1'),('Item','3')],[('Article','23'),('Paragraph','3')],'雇用保険法第二十三条第三項'),
 ('中小企業等経営強化法','421M60000400022','411AC0000000018',[('Article','3'),('Paragraph','2'),('Item','2'),('Subitem1','5')],[('Article','32'),('Paragraph','2')],'第三十二条第二項'),
]
out=[]
for name,source,target,sp,tp,literal in cases:
 a,af=load(source);b,bf=load(target)
 rows=t.timeline(a,b,af,bf,tuple(sp),tuple(tp),literal,'2026-12-08')
 counts=collections.Counter((r['sourceStatus']+'/'+r['target']['status']) for r in rows)
 compact=[{'date':r['day'],'sourceStatus':r['sourceStatus'],'sourceRevision':r['source']['revisionIds'],'targetStatus':r['target']['status'],'targetRevision':r['target']['revisionIds']} for r in rows]
 out.append({'name':name,'sourceLaw':source,'targetLaw':target,'sourcePath':sp,'targetPath':tp,'literal':literal,'counts':counts,'dates':compact})
 print(name,counts)
Path('output/temporal-batch.json').write_text(json.dumps({'asOf':'2026-12-08','cases':out},ensure_ascii=False,indent=2))
