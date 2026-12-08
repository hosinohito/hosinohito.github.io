import importlib.util
from pathlib import Path
s=importlib.util.spec_from_file_location('m',Path(__file__).with_name('defunct-agencies.py'));m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
assert not m.PAT.search('厚生労働大臣及び厚生労働省令')
assert m.PAT.search('大蔵大臣に送付する').group()=='大蔵大臣'
q='明治二十六年大蔵省訓令第四十号';h=m.PAT.search(q);assert m.classify(q,h,'MainProvision')=='legal-instrument-name'
q='大蔵大臣が指定する';h=m.PAT.search(q);assert m.classify(q,h,'SupplProvision')=='supplementary'
print('PASS')
