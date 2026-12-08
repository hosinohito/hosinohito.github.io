import importlib.util
from pathlib import Path
s=importlib.util.spec_from_file_location('m',Path(__file__).with_name('unified-citation-ledger.py'));m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
assert m.pos({'reference':'前項'},'前項の規定による前項','relative-refs')==0
assert m.pos({'reference':'同項','position':5},'同項と前項同項','context-refs')==5
assert m.pos({'reference':'同項'},'同項と前項同項','context-compound-refs') is None
assert m.pos({'reference':'同項'},'前項の同項','context-compound-refs')==3
assert m.normtarget({'target':[['Article','1']]},8,'context-refs')=={'scopeIndex':8,'path':[['Article','1']]}
print('PASS')
