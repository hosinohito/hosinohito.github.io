"""Replay two manually reviewed discrepancies from official e-Gov full revisions."""
import importlib,json,sys
from pathlib import Path
m=importlib.import_module('revision-diff')
base=Path(sys.argv[1])
def inv(rev):
 x=json.loads((base/(rev+'.json')).read_text())
 return {p:v for (s,p),v in m.inventory(x).items() if s[0]=='MainProvision'}
def key(a,p=1,i=None,j=None):
 return (('Article',str(a)),('Paragraph',str(p)))+((('Item',str(i)),) if i is not None else ())+((('Subitem1',str(j)),) if j is not None else ())
x=inv('351M50000008031_20071001_419M60000008126')
assert '第十三条第一項の債務に関する計算書' in x[key(13)][0]
assert '収入支出決算書及び債務に関する計算書' in x[key(11)][0]
a=inv('420M60000440001_20250401_507M60000440001')
b=inv('420M60000440001_20250613_507M60000440002')
assert a[key(5,1,2)]==b[key(3,1,2)]
for j in [3,4,5,7,8,9,10,12]:
 assert key(4,1,2,j) in a and key(4,1,2,j) not in b and key(2,1,2,j) in b
for i in [3,4,5,6]:
 assert key(4,1,i) in a and key(2,1,i) in b
assert all(key(4,1,i) not in b for i in [4,5,6])
print('Two reviewed discrepancy fixtures passed')
