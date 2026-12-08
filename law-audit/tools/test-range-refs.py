import importlib.util
from lxml import etree as E
s=importlib.util.spec_from_file_location('r','range-refs.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
def wrap(text):
 return E.fromstring(f'<Law><LawBody><MainProvision><Article Num="1"><Paragraph Num="1"><ParagraphSentence><Sentence>{text}</Sentence></ParagraphSentence></Paragraph><Paragraph Num="2"/></Article><Article Num="1_2"/><Article Num="2"/></MainProvision></LawBody></Law>')
def case(q):return list(m.scan(wrap(q)))[0]
assert case('第一条から第二条までの規定。')['positions']==[0,2]
assert case('第一条の二から第二条までの規定。')['positions']==[1,2]
assert case('第二条から第一条までの規定。')['status']=='reversed'
assert case('第一条から第三条までの規定。')['status']=='endpoint-missing'
assert case('第一項から第二項までの規定。')['status']=='ordered'
assert not list(m.scan(wrap('他法第一条から第二条までの規定。')))
print('6 cases passed')
