import importlib.util
from lxml import etree as E
s=importlib.util.spec_from_file_location('d','displayed-labels.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
def root(s):return E.fromstring('<Law><LawBody><AppdxTable><AppdxTableTitle>別表第二号</AppdxTableTitle>'+s+'</AppdxTable></LawBody></Law>')
def i(n,l):return f'<Item Num="{n}"><ItemTitle>{l}</ItemTitle><ItemSentence><Sentence>本文</Sentence></ItemSentence></Item>'
assert list(m.scan(root(i(30,'第８５')+i(2,'第85'))))[0]['type']=='different-num-same-label'
assert not list(m.scan(root(i(2,'第2')+i(2,'第85'))))
assert not list(m.scan(root(i(2,'')+i(2,''))))
assert list(m.scan(root(i(2,'二')+i(2,'二'))))[0]['type']=='same-num-and-label'
assert not list(m.scan(root('<TableStruct>'+i(1,'一')+'</TableStruct><TableStruct>'+i(1,'一')+'</TableStruct>')))
print('5 cases passed')
