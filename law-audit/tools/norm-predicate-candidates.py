"""Grammar candidates from Japanese legal predicates, including effects and non-suru verbs.
Markers identify possible rule type, never legal applicability.
"""
import collections,gzip,hashlib,importlib.util,json,re,sys,zipfile
from pathlib import Path
from lxml import etree as E
s=importlib.util.spec_from_file_location('a',Path(__file__).with_name('article-rule-ledger.py'));a=importlib.util.module_from_spec(s);s.loader.exec_module(a)
# Rule endings are not restricted to the verb する.
TERMINAL={
 'effort':r'(?:努めなければならない|努めるものとする|努めるべきである)$',
 'duty':r'(?:なければならない|ねばならない|べきものとする|[うくぐすつぬぶむる]ものとする|すべし|スベシ|シナケレバナラナイ)$',
 'prohibition':r'(?:てはならない|ではならない|してはならぬ|スヘカラス|スベカラズ)$',
 'permission':r'(?:ことができる|ことを得る|コトヲ得|コトヲ得ル|コトヲ得ベシ|てもよい)$',
 'exemption':r'(?:この限りでない|この限りではない|要しない|適用しない|適用しないものとする|なくてもよい(?:ものとする)?|するを要しない|足りる|課さない|課することができない|免除する|含まれないものとする)$',
 'effect':r'(?:施行する|施行ス|適用する|準用する|読み替える|読み替えて適用する|とみなす|効力を有する|効力を失う|効力を生ずる|効力を生じる|従前の例による|従前の例によるものとする|の例による|例によるものとする|こととする|とする|定める|算定する|計算する|発生する|消滅する|取得する|承継する|解散する)$',
 'definition':r'(?:をいう|を言う|を謂う|ヲ謂フ|を指す)$',
 'penalty':r'(?:に処する|に処す|を科する|を併科する|を没収する|を科す)$',
 'right':r'(?:権利を有する|請求権を有する|権利がある)$'
}
RX={k:re.compile(v) for k,v in TERMINAL.items()}
DEF=re.compile(r'(?:以下|この(?:条|項|節|章|款)において)[^。]{0,100}?「[^「」]{1,60}」(?:と|ヲ)(?:いう|称する|謂フ)')
DELEGATE=re.compile(r'(?:政令|内閣府令|省令|規則|主務大臣|大臣)で定め(?:る|た)')
ACTOR=re.compile(r'(?:大臣|知事|長官|市町村長|委員会|行政庁|機構|政府|国|裁判所|委員長|人事院|議会|主務官庁)')
POWER_END=re.compile(r'(?:ことができる|ことを得る|コトヲ得|を定める|が定める|を命ずる|を指定する)$')
def top_text(q):
 # Keep punctuation inside quotations/parenthesized clauses from controlling the outer predicate.
 stack=[];out=[];openers={'（':'）','(' :')','「':'」','『':'』','［':'］','【':'】','〔':'〕'}
 for ch in q:
  if ch in openers:stack.append(openers[ch]);continue
  if stack:
   if ch==stack[-1]:stack.pop()
   continue
  out.append(ch)
 return ''.join(out).rstrip('。'),not stack
def classify(q):
 outer,balanced=top_text(q);hits={}
 if not balanced:return {}
 for k,rx in RX.items():
  m=rx.search(outer)
  if m:hits[k]={'kind':'outer-terminal','marker':m[0]}
 if 'effort' in hits and 'duty' in hits:del hits['duty']
 if re.search(r'(?:次に掲げるもの|次の各号に掲げるもの)とする$',outer):
  hits['definition']={'kind':'enumerated-designation','marker':'列挙対象'}
  hits.pop('duty',None)
 if 'effect' in hits:
  # Preserve legal effect without treating the bare ものとする form as an obligation.
  if hits['effect']['marker'] in ('とする','こととする') and 'duty' in hits:
   del hits['effect']
 if 'duty' not in hits and (embedded:=re.search(r'なければならない(?=.{1,80}$)',outer)):
  hits['duty']={'kind':'embedded-obligation-possible','marker':embedded[0]}
 if DEF.search(q):hits['definition']={'kind':'embedded-definition','marker':DEF.search(q)[0]}
 if POWER_END.search(outer) and (ACTOR.search(outer.split('、')[0][:100]) or ACTOR.search(outer.rsplit('、',1)[-1][:100])):
  hits['power']={'kind':'possible-public-authority','marker':POWER_END.search(outer)[0]}
 if DELEGATE.search(outer):
  hits.setdefault('power',{'kind':'delegation-marker','marker':DELEGATE.search(outer)[0]})
 return hits
def run(z,day,out):
 c=collections.Counter();types=collections.Counter();articles=collections.Counter();bytype=collections.Counter();sample=[]
 with gzip.open(out,'wt') as f:
  for lid,(d,v,n) in sorted(a.i.choose(z,day).items()):
   rev=d+'_'+v;root=E.fromstring(z.read(n),parser=E.XMLParser(resolve_entities=False,no_network=True,huge_tree=True));body=root.find('LawBody')
   for si,sc in enumerate(body):
    if sc.tag not in ('MainProvision','SupplProvision'):continue
    for e in sc.iter('Sentence'):
     if a.excluded(e):continue
     q=a.i.compact(''.join(e.itertext()));c['visible-sentences']+=1;hits=classify(q)
     if not hits:continue
     xp=e.getroottree().getpath(e);sid=a.sha(lid+'|'+rev+'|'+xp);art=next(iter(e.iterancestors('Article')),None);aid=a.sha(lid+'|'+rev+'|'+art.getroottree().getpath(art)) if art is not None else None
     c['candidate-sentences']+=1;types.update(hits.keys())
     if aid:articles[aid]+=1
     row=dict(sourceId=sid,articleId=aid,law=lid,revision=rev,scopeIndex=si,xmlPath=xp,textHash=a.sha(q),quote=q,candidateTypes=hits)
     f.write(json.dumps(row,ensure_ascii=False,separators=(',',':'))+'\n')
 return {'counts':c,'candidateTypes':types,'articlesWithCandidates':len(articles),'note':'Entire fixed corpus screened using general terminal predicates and explicit definition/delegation markers; a candidate type is neither an independent reading nor a resolved rule.'}
if __name__=='__main__':
 r=run(zipfile.ZipFile(sys.argv[1]),sys.argv[2],sys.argv[3]);Path(sys.argv[4]).write_text(json.dumps(r,ensure_ascii=False,indent=2));print(r)
