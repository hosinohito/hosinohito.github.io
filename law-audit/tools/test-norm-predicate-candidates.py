import importlib.util
from pathlib import Path
s=importlib.util.spec_from_file_location('m',Path(__file__).with_name('norm-predicate-candidates.py'));m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
assert 'effect' in m.classify('この法律は、公布の日から施行する。')
assert 'duty' in m.classify('市町村は体制の整備を図るものとする。')
assert 'effort' in m.classify('事業者は改善するよう努めなければならない。') and 'duty' not in m.classify('事業者は改善するよう努めなければならない。')
assert 'power' in m.classify('委員会は権限を行うことができる。')
assert 'definition' in m.classify('対象の種類は、次に掲げるものとする。')
assert 'exemption' in m.classify('ただし、対象者には適用しない。')
assert 'duty' not in m.classify('「しなければならない」とあるのは「する」とする。')
print('PASS')
