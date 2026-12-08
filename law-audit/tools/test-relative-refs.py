import importlib.util
from lxml import etree as E
s=importlib.util.spec_from_file_location('rel','relative-refs.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
def p(n,t):return f'<Paragraph Num="{n}"><ParagraphSentence><Sentence>{t}</Sentence></ParagraphSentence></Paragraph>'
def a(n,ps):return f'<Article Num="{n}">{ps}</Article>'
def root(main,extra=''):return E.fromstring(f'<Law><LawBody><MainProvision>{main}</MainProvision>{extra}</LawBody></Law>')
r=root(a(1,p(1,'次項の規定。')+p(2,'前項の規定。'))+a('1_2',p(1,'前条の規定。'))+a(2,p(1,'前条の規定。')))
x=list(m.scan(r));assert [i['target'] for i in x]==[(('Article','1'),('Paragraph','2')),(('Article','1'),('Paragraph','1')),(('Article','1'),),(('Article','1_2'),)]
r=root(a(1,p(1,'前項の規定。')), '<SupplProvision>'+a(1,p(1,'前条の規定。'))+'</SupplProvision>')
assert all(i['status']=='boundary' for i in m.scan(r))
assert not list(m.scan(root(a(1,p(1,'前条の二の規定。')))))
assert not list(m.scan(root(a(1,p(1,'法第三条及び前項の規定。')))))
print('7 cases passed')
