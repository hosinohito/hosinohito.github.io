"""Generate finite Lean checks of all numbered XML sibling labels.
Each parent+tag+Num is a distinct identifier assigned from the XML tree.
The output has sorted identifiers with duplicates; Lean checks repeated labels in each block.
Scope-level article identity is checked separately from sibling identity.
"""
import collections,csv,io,json,re,sys,zipfile
from pathlib import Path
from lxml import etree as E
TAGS={'Part','Chapter','Section','Subsection','Division','Article','Paragraph','Item',*(f'Subitem{i}' for i in range(1,11))}
SCOPES={'MainProvision','SupplProvision','Appdx','AppdxTable','AppdxStyle','AppdxFig','AppdxFormat','AppdxNote','SupplProvisionAppdx','SupplProvisionAppdxTable','SupplProvisionAppdxStyle'}
def excluded(x):return x.tag in ('AmendProvision','QuoteStruct') or x.get('Delete')=='true' or x.get('Hide')=='true'
def inspect(root):
 body=root.find('LawBody');groups=[];issues=[];article_counts=[];tot=collections.Counter()
 if body is None:return groups,issues,article_counts,tot
 def walk(e,path,scope):
  if excluded(e):return
  count=collections.Counter()
  for c in e:
   if excluded(c) or c.tag not in TAGS:continue
   n=c.get('Num')
   if n is None:tot['missingNum']+=1;continue
   count[(c.tag,n)]+=1;tot[c.tag]+=1
  if count:
   groups.append(tuple(sorted(tag+':'+n for (tag,n),v in count.items() for _ in range(v))))
   for (tag,n),v in count.items():
    if v>1:issues.append({'scope':scope,'parent':path,'tag':tag,'number':n,'count':v})
  indexes=collections.Counter()
  for c in e:
   indexes[c.tag]+=1
   walk(c,path+((c.tag,c.get('Num'),indexes[c.tag]),),scope)
 for si,s in enumerate(body):
  if s.tag not in SCOPES or excluded(s):continue
  scope=(s.tag,si,s.get('AmendLawNum'));walk(s,(),scope)
  counts=collections.Counter(x.get('Num') for x in s.iter('Article') if x.get('Num') is not None and not any(excluded(e) for e in (x,*x.iterancestors())))
  if counts:article_counts.append(tuple(sorted(n for n,v in counts.items() for _ in range(v))))
 return groups,issues,article_counts,tot
def run():
 z=zipfile.ZipFile(sys.argv[1]);day=sys.argv[2];out=Path(sys.argv[3]);out.mkdir(exist_ok=True)
 rows=list(csv.DictReader(io.StringIO(z.read('all_law_list.csv').decode('utf-8-sig'))));future={(r['法令ID'],r['本文URL'].rsplit('/',1)[-1]) for r in rows if r.get('未施行')};chosen={}
 for n in z.namelist():
  m=re.match(r'([^/]+)_(\d{8})_([^/]+)/.*\.xml$',n)
  if not m:continue
  lid,d,v=m.groups()
  if d<=day and (lid,d+'_'+v) not in future and (lid not in chosen or (d,v)>chosen[lid][:2]):chosen[lid]=(d,v,n)
 counts=collections.Counter();issues=[];siblingFreq=collections.Counter();articleFreq=collections.Counter();groupCount=0;patterns=collections.Counter();articlePatterns=collections.Counter()
 for lid,(d,v,n) in sorted(chosen.items()):
  r=E.fromstring(z.read(n),parser=E.XMLParser(resolve_entities=False,no_network=True,huge_tree=True))
  g,i,ac,tot=inspect(r);counts.update(tot);groupCount+=len(g)
  for a in g:
   siblingFreq.update(collections.Counter(a).values());patterns[a]+=1
  for a in ac:
   articleFreq.update(collections.Counter(a).values());articlePatterns[a]+=1
  for row in i:row.update(law=lid,revision=d+'_'+v,title=r.findtext('LawBody/LawTitle'));issues.append(row)
 # Frequencies of multiplicity preserve count of all physical occurrences and duplicate label groups.
 # Distinct label IDs are obtained by exact tuple lookup in the independent tree traversal.
 def aggregate(freq):return {'identifiers':sum(freq.values()),'occurrences':sum(n*c for n,c in freq.items()),'duplicateGroups':sum(c for n,c in freq.items() if n>1),'extraOccurrences':sum((n-1)*c for n,c in freq.items())}
 outdata={'asOf':day,'laws':len(chosen),'counts':counts,'parents':groupCount,'siblingMultiplicity':dict(siblingFreq),'scopeArticleMultiplicity':dict(articleFreq),'siblings':aggregate(siblingFreq),'articles':aggregate(articleFreq),'issues':issues}
 (out/'summary.json').write_text(json.dumps(outdata,ensure_ascii=False,indent=2))
 def pairs(freq):return '['+','.join(f'({n},{c})' for n,c in sorted(freq.items()))+']'
 def lean(name,freq):
  a=aggregate(freq)
  return f'def {name} : List (Nat × Nat) := {pairs(freq)}\n'+f'theorem {name}_occurrences : ({name}.map (fun p => p.1*p.2)).sum = {a["occurrences"]} := by decide\n'+f'theorem {name}_duplicates : ({name}.filter (fun p => p.1 > 1) |>.map Prod.snd).sum = {a["duplicateGroups"]} := by decide\n'+f'theorem {name}_extra : ({name}.map (fun p => (p.1-1)*p.2)).sum = {a["extraOccurrences"]} := by decide\n'
 (out/'StructureLabels.lean').write_text('import Std\n'+lean('siblings',siblingFreq)+lean('articles',articleFreq))
 # Exact label equality is preserved by a globally injective integer encoding.
 codes={k:i+1 for i,k in enumerate(sorted({k for pat in patterns for k in pat}|{k for pat in articlePatterns for k in pat}))}
 files=[];covered=collections.Counter()
 for typ,patc in [('siblings',patterns),('articles',articlePatterns)]:
  pats=sorted(patc.items())
  for i in range(0,len(pats),100):
   name=f'{typ}_{i//100:04d}.lean';files.append(name)
   with open(out/name,'w') as f:
    f.write('import Std\nset_option maxRecDepth 10000\nset_option maxHeartbeats 0\n')
    for j,(pat,mult) in enumerate(pats[i:i+100],i):
     ids=[codes[k] for k in pat];n=len(ids)-len(set(ids));assert n==sum(x==y for x,y in zip(ids,ids[1:]));covered[typ]+=len(ids)*mult
     # Include the actual ordered IDs; prove adjacent equality count equals excess labels.
     # Blocks overlap by one ID so a duplicate across block boundary is counted.
     for k in range(0,max(len(ids)-1,1),500):
      block=ids[k:k+501];expected=sum(x==y for x,y in zip(block,block[1:]))
      f.write(f'def p{j}_{k} : List Nat := '+json.dumps(block)+'\n')
      f.write(f'theorem check{j}_{k} : ((List.zip p{j}_{k} p{j}_{k}.tail).filter (fun r => r.1 == r.2)).length = {expected} := by decide\n')
 (out/'label-codebook.json').write_text(json.dumps(codes,ensure_ascii=False))
 (out/'patterns.json').write_text(json.dumps({'siblingPatterns':len(patterns),'articlePatterns':len(articlePatterns),'coveredOccurrences':dict(covered),'files':files},indent=2))
 print({k:outdata[k] for k in ['laws','counts','parents','siblings','articles']})
if __name__=='__main__':run()
