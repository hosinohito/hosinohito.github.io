from provisos import extract
from lxml import etree as E
def wrap(s):
    return E.fromstring(f'<Law><LawBody><MainProvision><Article Num="1"><Paragraph Num="1"><ParagraphSentence>{s}</ParagraphSentence></Paragraph></Article></MainProvision></LawBody></Law>')
main='<Sentence Num="1" Function="main">甲は届け出なければならない。</Sentence>'
p='<Sentence Num="2" Function="proviso">ただし、乙については、この限りでない。</Sentence>'
a=list(extract(wrap(main+p)))[0]
assert a['status']=='single' and a['condition']=='乙' and a['main'][0][0]=='1'
assert list(extract(wrap(main+main+p)))[0]['status']=='multiple'
assert list(extract(wrap(p)))[0]['status']=='unlinked'
assert not list(extract(wrap('<Sentence>ただし、乙については、この限りでない。</Sentence>')))
print('4 cases passed')
