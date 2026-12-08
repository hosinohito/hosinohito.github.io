"""Historical positive/negative test using complete official revision JSON.
Fetch the two revisions named below from e-Gov API v2 law_data into the argument directory."""
import importlib,json,sys
from pathlib import Path
m=importlib.import_module('single-paragraph-refs')
base=Path(sys.argv[1])
for rev,expected in [('342AC0000000149_20240524_506AC0000000037',True),('342AC0000000149_20240626_506AC0000000067',False)]:
 x=json.loads((base/(rev+'.json')).read_text())
 rows=list(m.scan(m.from_json(x['law_full_text'])))
 assert any(r['reference']=='第四十一条第一項' and r['path']==(('Article','100'),('Paragraph','1'),('Item','6')) for r in rows)==expected
print('Historical before/after passed')
