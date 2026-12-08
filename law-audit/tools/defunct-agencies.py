"""Screen mentions of the departments abolished or renamed in the 2001 central-government reform."""
import collections,gzip,importlib.util,json,re,sys,zipfile
from pathlib import Path
from lxml import etree as E
s=importlib.util.spec_from_file_location('i',Path(__file__).with_name('integrated-rule-inventory.py'));i=importlib.util.module_from_spec(s);s.loader.exec_module(i)
NAMES=['総理府','大蔵省','文部省','厚生省','通商産業省','運輸省','郵政省','労働省','建設省','自治省','総務庁','経済企画庁','科学技術庁','環境庁','沖縄開発庁','国土庁','工業技術院','大蔵大臣','文部大臣','厚生大臣','通商産業大臣','運輸大臣','郵政大臣','労働大臣','建設大臣','自治大臣','総務庁長官','経済企画庁長官','科学技術庁長官','環境庁長官','沖縄開発庁長官','国土庁長官','工業技術院長']
# Avoid matching 厚生省 within a longer current compound name; match longest old titles.
PAT=re.compile('|'.join((r'(?<!厚生)'+re.escape(n) if n.startswith('労働') else re.escape(n)) for n in sorted(NAMES,key=len,reverse=True)))
HISTORY=re.compile(r'改正前|廃止前|従前|旧(?:法|令|規則)|昭和|平成(?:元|[一二三四五六七八九十]+)年')
def classify(q,m,scope):
 if scope=='SupplProvision':return 'supplementary'
 tail=q[m.end():];near=q[max(0,m.start()-90):m.end()+50]
 if tail.startswith(('令','訓令','通達','告示','設置法','組織令','組織規則')):return 'legal-instrument-name'
 if HISTORY.search(near):return 'historical-context'
 return 'current-main-candidate'
def run(z,day,out):
 c=collections.Counter();by=collections.Counter();examples=[]
 with gzip.open(out,'wt') as o:
  for lid,(d,v,n) in sorted(i.choose(z,day).items()):
   root=E.fromstring(z.read(n),parser=E.XMLParser(resolve_entities=False,no_network=True,huge_tree=True));body=root.find('LawBody');title=''.join(body.find('LawTitle').itertext())
   for sc in body.xpath('MainProvision|SupplProvision'):
    for sen in sc.iter('Sentence'):
     if any(x.tag in ('AmendProvision','QuoteStruct') or x.get('Delete')=='true' or x.get('Hide')=='true' for x in sen.iterancestors()):continue
     q=re.sub(r'\s+','',''.join(sen.itertext()));c['sentences']+=1
     for m in PAT.finditer(q):
      status=classify(q,m,sc.tag);c[status]+=1;by[m[0]]+=1
      r=dict(law=lid,revision=d+'_'+v,title=title,xmlPath=sen.getroottree().getpath(sen),name=m[0],offset=m.start(),status=status)
      o.write(json.dumps(r,ensure_ascii=False)+'\n')
      if status=='current-main-candidate' and len(examples)<30:examples.append({**r,'quote':q})
 return {'counts':c,'mentionsByName':by,'examples':examples,'source':'https://www.shugiin.go.jp/internet/itdb_housei.nsf/html/housei/h145102.htm','effectiveSource':'https://www.shugiin.go.jp/internet/itdb_housei.nsf/html/housei/h146160.htm','note':'Surface screen; supplementary and historical/instrument titles separated, not necessarily errors. Current names are not included.'}
if __name__=='__main__':
 r=run(zipfile.ZipFile(sys.argv[1]),sys.argv[2],sys.argv[3]);Path(sys.argv[4]).write_text(json.dumps(r,ensure_ascii=False,indent=2));print(r['counts'])
