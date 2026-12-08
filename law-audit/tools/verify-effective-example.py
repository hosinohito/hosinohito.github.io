"""Check 2012 Act 53's actual integrated supplement and original Act 53 (paragraph 2).
Original source: https://www.shugiin.go.jp/internet/itdb_housei.nsf/html/housei/18020120801053.htm
The manually transcribed paragraph is separate from the integrated XML.
"""
import importlib.util,json,sys,zipfile
from pathlib import Path
from lxml import etree as E
s=importlib.util.spec_from_file_location('e',Path(__file__).with_name('effective-date-clauses.py'));m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
OLD='労働者派遣事業の適正な運営の確保及び派遣労働者の就業条件の整備等に関する法律'
NEW='労働者派遣事業の適正な運営の確保及び派遣労働者の保護等に関する法律'
def main(z):
 n=max(n for n in z.namelist() if n.startswith('403AC0000000077_') and n.endswith('.xml') and n.split('_')[1]<='20261208')
 r=E.fromstring(z.read(n));sc=next(s for s in r.xpath('LawBody/SupplProvision') if '法律第五三号' in (s.get('AmendLawNum') or ''))
 a=sc.find('Article[@Num="31"]');effective=m.effective(sc.find('Article[@Num="1"]'));coords=list(m.coordination(a))
 assert len(effective)==3 and [x['kind'] for x in effective]==['delegated','delegated','other-event']
 assert len(coords)==1 and coords[0]['replacement']['old']==OLD and coords[0]['replacement']['new']==NEW
 # Original authoritative legislature text, paragraph 2 (not present in this integrated excerpt).
 raw='労働者派遣法等一部改正法の施行の日が附則第一条第一号に掲げる規定の施行の日前である場合（前項に規定する場合を除く。）には、附則第五条第四号中「'+OLD+'」とあるのは、「'+NEW+'」とする。'
 a2=E.Element('Article');E.SubElement(a2,'Sentence').text=raw
 p2=next(m.coordination(a2))
 assert p2['conditionExclusion']=='前項に規定する場合を除く。'
 assert p2['replacement']['selector']=='附則第五条第四号' and p2['replacement']['old']==OLD and p2['replacement']['new']==NEW
 assert '附則第五条' in effective[1]['selector'] and '第三十一条第二項' in effective[1]['selector']
 return {'sourceLaw':'403AC0000000077','integratedXML':n,'amendLaw':'平成24年法律53号','officialSource':'https://www.shugiin.go.jp/internet/itdb_housei.nsf/html/housei/18020120801053.htm','branches':effective,'integratedArticle31Conditions':len(coords),'originalParagraph2Parsed':True,'paragraph2':{k:v for k,v in p2.items() if k!='source'},'note':'統合された元法令の附則は改正法全体を含まない。原改正法の第31条第2項を別途照合。'}
if __name__=='__main__':
 result=main(zipfile.ZipFile(sys.argv[1]));Path(sys.argv[2]).write_text(json.dumps(result,ensure_ascii=False,indent=2));print('actual amendment example passed')
