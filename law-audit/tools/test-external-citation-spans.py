import importlib.util
from pathlib import Path
s=importlib.util.spec_from_file_location('m',Path(__file__).with_name('external-citation-spans.py'));m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
r=[('a','1','1','前条により'),('b','1','2','前条により前項を適用')]
assert m.source_match(r,'前条')[1]=='ambiguous'
assert m.source_match(r,'前項')[0]==('b','前条により前項を適用',5)
assert m.source_match(r,'前条','1','1')[0]==('a','前条により',0)
assert m.source_match(r,'次条')[1]=='unmatched'
print('PASS')
