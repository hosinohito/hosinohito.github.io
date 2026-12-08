import importlib.util
from lxml import etree as E
s=importlib.util.spec_from_file_location('t','table-law-check.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
titles={'国家戦略特別区域法','男女共同参画社会基本法'}
assert m.check_cell('国家戦略特別区域諮問会議',titles)=='not-law-name'
assert m.check_cell('国家戦略特別区域法',titles)=='known'
assert m.check_cell('国家戦略特別区域法（平成二十五年法律第百七号）',titles)=='known-numbered'
assert m.check_cell('国家戦略特別区域法及び男女共同参画社会基本法',titles)=='known-compound'
assert m.check_cell('存在しない法',titles)=='unknown-law-name'
template='<Law><LawBody><MainProvision><Article Num="1"><Paragraph Num="1"><ParagraphSentence><Sentence>{}</Sentence></ParagraphSentence><TableStruct><Table><TableRow><TableColumn>会議</TableColumn><TableColumn>国家戦略特別区域法</TableColumn></TableRow></Table></TableStruct></Paragraph></Article></MainProvision></LawBody></Law>'
assert len(list(m.scan(E.fromstring(template.format('同表の下欄に掲げる法律（これらに基づく命令を含む。）の定めるところによる。')),titles)))==1
assert not list(m.scan(E.fromstring(template.format('次の表に掲げる。')),titles))
print('7 cases passed')
