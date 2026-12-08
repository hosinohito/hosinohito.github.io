import importlib.util
from lxml import etree as E
s=importlib.util.spec_from_file_location('annex','annex-refs.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
def root(q,labels):
 tables=''.join(f'<AppdxTable><AppdxTableTitle>{n}</AppdxTableTitle></AppdxTable>' for n in labels)
 return E.fromstring(f'<Law><LawBody><MainProvision><Article Num="1"><Paragraph Num="1"><ParagraphSentence><Sentence>{q}</Sentence></ParagraphSentence></Paragraph></Article></MainProvision>{tables}</LawBody></Law>')
assert m.scan(root('別表第一号に定める。',['別表第一号']))[1][0]['status']=='exists'
assert m.scan(root('この省令の別表第二の三による。',['別表第二の三']))[1][0]['key']=='2_3'
assert m.scan(root('別表第一に定める。',['別表第二']))[1][0]['status']=='absent-candidate'
assert m.scan(root('別表第一に定める。',['別表第一','別表第一号']))[1][0]['status']=='ambiguous'
assert not m.scan(root('他の法律の別表第一に定める。',['別表第一']))[1]
assert m.scan(root('別表第一表に定める。',['第一表']))[1][0]['status']=='exists'
assert m.scan(root('別表第一の一の項に掲げる。',['別表第一']))[1][0]['status']=='table-only-row-unresolved'
assert m.scan(root('別表第一の一の項に掲げる。',['別表第一','別表第一の一']))[1][0]['status']=='row-scope-ambiguous'
assert m.scan(root('別表第一号に定める。',['別表']))[1][0]['status']=='table-only-row-unresolved'
assert m.scan(root('別表第一の二の表による。',['別表第一']))[1][0]['status']=='table-only-row-unresolved'
assert m.scan(root('別表第五の一及び七の項による。',['別表第五']))[1][0]['status']=='table-only-row-unresolved'
print('11 cases passed')
