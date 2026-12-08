"""Verify a source reference and its moved definition in the archived e-Gov XML.
Historical original enactments and renumbering are separately cited.
"""
import json,sys,zipfile,re
from pathlib import Path
from lxml import etree as E
def load(z,lid,rev):
 k=lid+'_'+rev;return E.fromstring(z.read(k+'/'+k+'.xml'))
def run(z):
 a='325AC0000000226';ar='20261124_508AC0000000002';b='422AC0000000008';br='20260401_507AC0000000013'
 x=load(z,a,ar);y=load(z,b,br)
 p=x.xpath('LawBody/MainProvision//Article[@Num="757"]/Paragraph[@Num="1"]/Item[@Num="4"]')
 assert len(p)==1
 source=re.sub(r'\s+','',''.join(p[0].itertext()))
 assert '第二条第一項第九号に規定する適用実態調査' in source
 target=y.xpath('LawBody/MainProvision//Article[@Num="2"]/Paragraph[@Num="1"]/Item')
 assert [q.get('Num') for q in target]==list(map(str,range(1,9)))
 term=target[-1].findtext('ItemSentence/Column[@Num="1"]/Sentence')
 assert term=='適用実態調査'
 return {'sourceLaw':a,'sourceRevision':ar,'sourcePath':['757','1','4'],'targetLaw':b,'targetRevision':br,'targetPath':['2','1','9'],'actualDefinition':['2','1','8'],'targetItemNumbers':[q.get('Num') for q in target],
 'originalEnactedSource':'https://www.shugiin.go.jp/internet/itdb_housei.nsf/html/housei/17420100331004.htm',
 'originalEnactedTarget':'https://www.shugiin.go.jp/internet/itdb_housei.nsf/html/housei/17420100331008.htm',
 'renumberingAct':'https://www.shugiin.go.jp/internet/itdb_housei.nsf/html/housei/20120200331008.htm','renumberingProvision':'附則第141条','renumberingEffective':'2022-04-01','note':'2010 enacted texts agree on item 9; 2020 law renumbers it to item 8, effective in 2022. The specified source archive retains item 9. Subsequent source revision not downloaded.'}
if __name__=='__main__':
 r=run(zipfile.ZipFile(sys.argv[1]));Path(sys.argv[2]).write_text(json.dumps(r,ensure_ascii=False,indent=2));print(r['targetItemNumbers'])
