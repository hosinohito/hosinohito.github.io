"""Source-canonical candidate rule inventory for the full XML corpus.
One unique XML sentence node per record, multiple advisory components rather than conflated rules.
No legal semantic certainty is inferred from surface labels.
"""
import collections,csv,gzip,hashlib,importlib.util,io,json,re,sys,zipfile
from pathlib import Path
from lxml import etree as E
def load(name):
 s=importlib.util.spec_from_file_location(name,Path(__file__).with_name(name+'.py'));m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
terminal=load('norm-terminal');nested=load('norm-nested-clauses');fallback=load('norm-outer-effects');event=load('norm-event-effects');lattice=load('norm-span-lattice-v2');rank=load('norm-span-rank');column=load('definition-column-links')
TAGS={'Article','Paragraph','Item',*(f'Subitem{i}' for i in range(1,11))}
def compact(s):return re.sub(r'\s+','',s)
def key(lid,rev,scope,path,num,q):return (lid,rev,scope,tuple(map(tuple,path)),num,hashlib.sha256(compact(q).encode()).digest())
def old_index(path,mode):
 result=collections.defaultdict(list)
 for line in gzip.open(path,'rt'):
  r=json.loads(line);k=key(r['law'],r['revision'],r['scopeIndex'],r['path'],r.get('sentence',r.get('sentenceNum')),r['quote']);result[k].append(r['normType'] if mode=='broad' else r['type'])
 return result
def choose(z,day):
 rows=list(csv.DictReader(io.StringIO(z.read('all_law_list.csv').decode('utf-8-sig'))));future={(r['法令ID'],r['本文URL'].rsplit('/',1)[-1]) for r in rows if r.get('未施行')};chosen={}
 for name in z.namelist():
  m=re.match(r'([^/]+)_(\d{8})_([^/]+)/.*\.xml$',name)
  if m:
   lid,d,v=m.groups()
   if d<=day and (lid,d+'_'+v) not in future and (lid not in chosen or (d,v)>chosen[lid][:2]):chosen[lid]=(d,v,name)
 return chosen
def components(q,broad,narrow):
 e=event.parse(q)
 if not (broad or narrow or e):return None
 t=terminal.parse(q);layers=nested.layers(q);outer=fallback.parse(q) if not t else None
 r=lattice.lattice(q) if narrow else None
 # The old labels are not merged with a nested definition into one legal effect.
 return {'broadLabels':broad,'narrowLabels':narrow,'terminalLabel':t['type'] if t else None,'eventLabel':e['type'] if e else None,
 'fallbackLabel':outer,'nestedDefinitionCount':len(layers['definitions']) if layers else None,'nestedEffectCount':len(layers['effects']) if layers else None,
 'conditionAnchors':r['conditions'] if r else [],'rankedConditions':rank.choose(r) if r else [],'topicCandidates':r['topicCandidates'] if r else [],
 'semanticStatus':'candidate'}
def status(c):
 if c['terminalLabel']:return 'terminal'
 if c['eventLabel']:return 'event'
 if c['fallbackLabel']:return 'fallback'
 if c['nestedDefinitionCount'] or c['nestedEffectCount']:return 'nested-only'
 return 'unclassified-marker'
def run(z,day,broad_file,narrow_file,dst):
 broad=old_index(broad_file,'broad');narrow=old_index(narrow_file,'narrow');seen_b=collections.Counter();seen_n=collections.Counter();chosen=choose(z,day)
 c=collections.Counter();categories=collections.Counter();perlaw={};samples=[];sourceids=set()
 with gzip.open(dst,'wt') as out:
  for lid,(d,v,name) in sorted(chosen.items()):
   rev=d+'_'+v;root=E.fromstring(z.read(name),parser=E.XMLParser(resolve_entities=False,no_network=True,huge_tree=True));body=root.find('LawBody');local=collections.Counter()
   for si,scope in enumerate(body):
    if scope.tag not in ('MainProvision','SupplProvision'):continue
    for sent in scope.iter('Sentence'):
     ancestors=list(sent.iterancestors())
     if any(x.tag in ('AmendProvision','QuoteStruct') or x.get('Delete')=='true' or x.get('Hide')=='true' for x in ancestors):continue
     c['visible-sentences']+=1;local['visible-sentences']+=1;q=compact(''.join(sent.itertext()))
     path=[(x.tag,x.get('Num','')) for x in reversed(ancestors) if x.tag in TAGS]
     k=key(lid,rev,si,path,sent.get('Num'),q);b=broad.get(k,[]);n=narrow.get(k,[])
     if b:seen_b[k]+=1
     if n:seen_n[k]+=1
     comp=components(q,b,n)
     if comp is None:categories['no-surface-marker']+=1;continue
     xpath=sent.getroottree().getpath(sent);sid=hashlib.sha256((lid+'|'+rev+'|'+xpath).encode()).hexdigest()
     if sid in sourceids:raise ValueError('duplicate canonical source id')
     sourceids.add(sid)
     cat=status(comp);categories[cat]+=1;local['candidates']+=1
     if b and n:c['both-old-families']+=1
     if comp['eventLabel']:c['event-component']+=1
     if comp['nestedDefinitionCount']:c['nested-definition-component']+=1
     if comp['conditionAnchors']:c['condition-component']+=1
     if sent.get('Function')=='proviso':c['proviso-record']+=1
     p=sent.getparent()
     parent_sentence=p if p.tag=='ItemSentence' else p.getparent() if p.tag=='Column' and p.getparent().tag=='ItemSentence' else None
     pair=column.parse(parent_sentence) if parent_sentence is not None and p.tag=='Column' and p.get('Num')=='2' else None
     if pair:c['column-term-component']+=1
     row=dict(sourceId=sid,law=lid,revision=rev,scopeIndex=si,path=path,xmlPath=xpath,textHash=hashlib.sha256(q.encode()).hexdigest(),sentence=sent.get('Num'),proviso=sent.get('Function')=='proviso',category=cat,components=comp)
     if pair:row['columnTerm']=pair[0]
     out.write(json.dumps(row,ensure_ascii=False,separators=(',',':'))+'\n')
     if lid=='334AC0000000141' and path and path[0][1] in ('7','8','9','18','20','27','90','94') and scope.tag=='MainProvision':samples.append({**row,'quote':q})
   perlaw[lid]=dict(local)
 c['canonical-candidates']=len(sourceids);c['broad-index-records']=sum(map(len,broad.values()));c['narrow-index-records']=sum(map(len,narrow.values()))
 c['broad-index-unmatched']=sum(len(v) for k,v in broad.items() if not seen_b[k]);c['narrow-index-unmatched']=sum(len(v) for k,v in narrow.items() if not seen_n[k])
 c['broad-index-multiplicity-ambiguous']=sum(1 for k,v in broad.items() if seen_b[k] and (len(v)!=1 or seen_b[k]!=1));c['narrow-index-multiplicity-ambiguous']=sum(1 for k,v in narrow.items() if seen_n[k] and (len(v)!=1 or seen_n[k]!=1))
 assert sum(categories.values())==c['visible-sentences'];assert sum(v for k,v in categories.items() if k!='no-surface-marker')==len(sourceids)
 return {'laws':len(chosen),'asOf':day,'counts':c,'exclusiveStatusCounts':categories,'pensionExamples':samples,'note':'Canonical source nodes; candidate components may coexist. Source inventory does not imply semantic rules extracted.'}
if __name__=='__main__':
 r=run(zipfile.ZipFile(sys.argv[1]),sys.argv[2],sys.argv[3],sys.argv[4],sys.argv[5]);Path(sys.argv[6]).write_text(json.dumps(r,ensure_ascii=False,indent=2));print(r['counts'],r['exclusiveStatusCounts'])
