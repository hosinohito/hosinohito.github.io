"""Regression test over retrieved e-Gov law_data JSON files.
See historical-regressions.json for exact revision IDs and official correction sources.
Store the six JSON files in a temporary directory, then run this script with that directory.
"""
import importlib.util,json,sys
from pathlib import Path
base=Path(sys.argv[1])
def mod(name,f):
 s=importlib.util.spec_from_file_location(name,Path(__file__).with_name(f));m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
r=mod('r','retarget-check.py');t=mod('t','term-variant-check.py')
def get(name):return json.loads((base/(name+'.json')).read_text())
a,b,c,d=map(get,['election-pre2018','election-broken','election-pre2021','election-fixed'])
e=r.find(a,b);assert len(e['candidates'])==1
hit=e['candidates'][0];assert hit['source']==(('Article','244'),('Paragraph','1'),('Item','2_2'))
assert hit['movedTarget']==(('Article','142_4'),('Paragraph','7'))
src,old,new=hit['source'],hit['oldTarget'],hit['movedTarget']
assert r.unique_main(c)[src]==r.unique_main(a)[src]
assert [k for k,q in r.references(r.unique_main(d)[src])]==[new]
assert r.unique_main(a)[old]==r.unique_main(b)[new]
p,q=map(get,['jas-pre2022','jas-fixed']);x=t.review(t.all_sentences(p));y=t.review(t.all_sentences(q))
assert len(x['candidates'])==1 and x['candidates'][0]['variant']=='指定農林物質' and len(y['candidates'])==0
print('2 historical regressions passed')
