import importlib.util
from pathlib import Path
s=importlib.util.spec_from_file_location('m',Path(__file__).with_name('citation-graph-audit.py'));m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
g={'a':{'b'},'b':{'a','c'},'c':{'d'},'d':{'c'},'e':{'f'},'g':{'g'}}
r={frozenset(x) for x in m.scc(g)}
assert r=={frozenset(x) for x in [('a','b'),('c','d'),('e',),('f',),('g',)]}
print('PASS')
