import importlib.util
from pathlib import Path
from lxml import etree as E
s=importlib.util.spec_from_file_location('m',Path(__file__).with_name('explicit-inactive-targets.py'));m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
for xml,expected in [('<Article><Paragraph><Sentence>削除</Sentence></Paragraph></Article>',True),('<Article><Sentence>削除すること</Sentence></Article>',False),('<Article><Sentence>削除</Sentence><Sentence>他の規定</Sentence></Article>',False),('<Article><Sentence>削除</Sentence><QuoteStruct><Sentence>有効文</Sentence></QuoteStruct></Article>',True),('<Article/>',False)]:
 assert m.deleted(E.fromstring(xml))==expected
print('PASS')
