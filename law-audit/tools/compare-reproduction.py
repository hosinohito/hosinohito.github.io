"""Compare reproducible output files; gzip headers are ignored.
Only common filenames are counted; missing required artifacts are reported.
"""
import argparse,gzip,hashlib,json
from pathlib import Path
def digest(path):
 h=hashlib.sha256()
 with gzip.open(path,'rb') as f:
  for b in iter(lambda:f.read(4*1024*1024),b''):h.update(b)
 return h.hexdigest()
def compare(old,new):
 if old.name.endswith('.jsonl.gz'):return digest(old)==digest(new),'decompressed-sha256'
 if old.suffix=='.json':return json.loads(old.read_text())==json.loads(new.read_text()),'parsed-json'
 return old.read_bytes()==new.read_bytes(),'bytes'
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('expected',type=Path);p.add_argument('actual',type=Path);p.add_argument('report',type=Path);p.add_argument('--required',nargs='*');a=p.parse_args()
 names=a.required or sorted(x.name for x in a.actual.iterdir() if x.is_file() and (x.name.endswith('.jsonl.gz') or x.suffix=='.json') and (a.expected/x.name).exists())
 if not names:raise SystemExit('No files chosen')
 rows=[]
 for n in names:
  old,new=a.expected/n,a.actual/n
  if not old.is_file() or not new.is_file():rows.append({'file':n,'status':'missing'});continue
  same,method=compare(old,new);rows.append({'file':n,'method':method,'status':'equal' if same else 'different'})
 count={s:sum(r['status']==s for r in rows) for s in ('equal','different','missing')}
 a.report.write_text(json.dumps({'counts':count,'rows':rows,'note':'File equality is bytewise after gzip decompression or parsed JSON equality. This is not independent legal adjudication.'},indent=2))
 print(count);return int(count['different']+count['missing']>0)
if __name__=='__main__':raise SystemExit(main())
