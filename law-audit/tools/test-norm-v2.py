import importlib.util
s=importlib.util.spec_from_file_location('n','norm-v2.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
def rule(q):
 r=m.parse(q);r.update(scopeIndex=0,hasProviso=False);return r
d=rule('管理者は、申請を提出しなければならない。')
p=rule('管理者は、申請を提出してはならない。')
assert d['actor']==p['actor']=='管理者' and d['action']==p['action']=='申請を提出する'
assert len(list(m.conflicts([d,p])))==1
assert m.parse('災害の場合は、管理者は、申請を提出しなければならない。')['conditions']==['災害の場合は']
assert m.parse('管理者（甲、乙を含む。）は、報告しなければならない。')['actor']=='管理者（甲、乙を含む。）'
assert m.parse('管理者は、報告するよう努めなければならない。')['type']=='effort'
assert m.parse('ただし、管理者は、報告してはならない。') is None
d['hasProviso']=True;assert not list(m.conflicts([d,p]))
assert not list(m.conflicts([rule('災害の場合は、管理者は、申請を提出しなければならない。'),rule('災害の場合を除き、管理者は、申請を提出してはならない。')]))
print('8 cases passed')
