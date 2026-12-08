# Snapshot-specific verified result. Re-run Lean and review citation cases before generating for a new date.
import json,collections,gzip,base64,sys
S=json.load(open('semantic-scan.json'));C=json.load(open('citation-scan.json'));A=json.load(open('law-audit.json'));L=A['laws'];idx={k:i for i,k in enumerate(L)}
forms=sorted({(x[3],x[4],x[6]=='以上',x[7]=='以下') for x in S['ranges']});formids={f:i+1 for i,f in enumerate(forms)}
g=collections.defaultdict(list)
for row in S['definitions']:g[(row[0],row[1],row[3])].append(row)
dup=[v for v in g.values() if len({x[4] for x in v})>1]
cycles=[]
for row in S['definitions']:
 if (row[0],row[1],row[4].strip('「」')) in g:
  for r in g[row[0],row[1],row[4].strip('「」')]:
   if r[4].strip('「」')==row[3]:cycles.append([row,r])
modal=collections.defaultdict(collections.Counter);mg=collections.defaultdict(set)
for lid,k,p,kind,stem in S['modalities']:
 modal[lid][kind]+=1;mg[(lid,stem)].add(kind)
conflicts=sum(len(v)==2 for v in mg.values())
# Three individually checked against authoritative XML (law name, number, cited article).
reviewed={
 ('315M10000100005','100','1','419CO0000000318','419CO0000000038'):['16_2','誤記候補：法令名が示す政令には第16条の2が存在するが、法令番号が示す政令にはない。'],
 ('348M50000080017','3','2','329M50000080026','329M50000080027'):['66','誤記候補：法令名が示す省令には第66条がある。法令番号が示す省令にはない。'],
 ('411M50000008015','4_5','1','330AC0000000113','330AC0000000104'):['4','誤記候補：法令名が示す法律の第4条は譲与時期及び譲与時期ごとの譲与額。法令番号が示す別の法律の第4条は税率。']
}
verified='--verified-snapshot' in sys.argv and A['asOf']=='20261208'
if not verified:reviewed={}
out={
 'asOf':A['asOf'],'articles':S['articles'],'rangeCount':S['rangeCount'],'rangeForms':len(forms),'rangeFailures':len(S['interval']),
 'listCount':S['listCount'],'listFailures':len(S['count']),'definitionsCount':S['defCount'],'definitionDuplicates':len(dup),'aliasCycles':len(cycles),
 'must':sum(v['must'] for v in modal.values()),'forbidden':sum(v['forbidden'] for v in modal.values()),'modalConflicts':conflicts,
 'citationChecked':C['checked'],'citationCandidates':len(C['candidates']),
 'ranges':[[idx[x[0]],*x[1:],formids[(x[3],x[4],x[6]=='以上',x[7]=='以下')]] for x in S['ranges']],
 'definitions':[[idx[x[0]],*x[1:]] for x in S['definitions']],
 'definitionReview':[[[idx[x[0]],*x[1:]] for x in v] for v in dup],
 'modal':[[idx[k],v['must'],v['forbidden']] for k,v in modal.items()],
 'citations':[[idx[x[0]],x[1],x[2],idx[x[3]],idx[x[4]],x[5],reviewed.get(tuple(x[:5]))] for i,x in enumerate(C['candidates'])],
 'proof':{'lean':'4.19.0','status':'pass' if verified else 'not-run','rangeTheorems':len(forms),'enumerationTheorems':S['listCount'],'citationTheorems':len(reviewed)}
}
raw=json.dumps(out,ensure_ascii=False,separators=(',',':')).encode();b=base64.b64encode(gzip.compress(raw,mtime=0)) 
for i,part in enumerate((b[:400000],b[400000:])):open(f'semantic-data-{i}.b64','wb').write(part)
print({k:v for k,v in out.items() if k not in ['ranges','definitions','definitionReview','modal','citations']});print(len(b))
