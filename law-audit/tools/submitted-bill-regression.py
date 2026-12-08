"""Regression for a public submitted amendment's renumbering and the later official correction.
Only the affected three moved paragraphs and the cited correction are reconstructed; not the full 2018 proposal.
"""
import importlib.util,json,sys,collections
from pathlib import Path
def load(n):
 s=importlib.util.spec_from_file_location(n,Path(__file__).with_name(n+'.py'));m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
u=load('amendment-unified');ret=load('retarget-check')
def main(state):return {p:v[0] for (scope,p),v in state.items() if scope[0]=='MainProvision' and len(v)==1}
def movement_findings(before,after,moves):
 a,b=main(before),main(after);results=[]
 for old,new in moves:
  if old not in a or old not in b or new not in b or a[old]!=b[new] or a[old]==b[old]:continue
  for p in a.keys()&b.keys():
   if a[p]!=b[p]:continue
   for target,q in ret.references(b[p]):
    if target==old:results.append({'sourcePath':p,'reference':q,'oldTarget':old,'actualMovedTarget':new})
 return sorted(results,key=lambda r:(r['sourcePath'],r['oldTarget']))
def run(folder):
 p=Path(folder);old,official,fixed=[json.load(open(p/x)) for x in ('election-pre2018.json','election-broken.json','election-fixed.json')]
 initial=u.c.b.rev.inventory(old);expected=u.c.b.rev.inventory(official);final=u.c.b.rev.inventory(fixed)
 article=(('Article','142_4'),)
 moves=[(article+(('Paragraph',str(n)),),article+(('Paragraph',str(n+1)),)) for n in (6,5,4)]
 broken=u.apply(initial,[('move',a,b) for a,b in moves])
 # Verify the three moved paragraph bodies and the particular untouched citation against official 2018 result.
 bm,em=main(broken),main(expected)
 matched=[]
 for a,b in moves:
  for k in bm:
   if k[:len(b)]==b:
    assert bm[k]==em[k],(k,bm[k],em[k]);matched.append(k)
 src=(('Article','244'),('Paragraph','1'),('Item','2_2'))
 assert bm[src]==em[src]
 findings=movement_findings(initial,broken,moves)
 confirmed=[q for q in findings if q['sourcePath']==src]
 assert len(confirmed)==1
 assert confirmed[0]['oldTarget'] in bm  # mere existence would pass
 correction=json.load(open(p/'election-correction-commands.json'))[0]
 ops,_=u.parse(correction)
 revision=u.apply(broken,ops)
 assert main(revision)[src]==main(final)[src]
 clean=[q for q in movement_findings(initial,revision,moves) if q['sourcePath']==src]
 assert not clean
 return {'submittedBill':'第196回国会 参第17号','submittedSource':'https://www.shugiin.go.jp/internet/itdb_gian.nsf/html/gian/honbun/houan/g19606017.htm','correctionSource':'https://www.shugiin.go.jp/internet/itdb_housei.nsf/html/housei/20420210602051.htm','beforeRevision':old['revision_info']['law_revision_id'],'official2018Revision':official['revision_info']['law_revision_id'],'correctedRevision':fixed['revision_info']['law_revision_id'],'reconstructedMoves':moves,'officialEqualityMovedPaths':len(matched),'officialEqualityCitation':True,'oldTargetStillExists':True,'evidenceType':'structural target exists; same-text movement identifies the semantic-reference discrepancy subsequently corrected by the legislature','targetedBeforeFindings':confirmed,'targetedCorrectedFindings':clean,'otherPartialPlanCandidates':len(findings)-len(confirmed),'scope':'手動符号化した移動3操作と公式訂正命令1操作。2018法案全文の適用ではない。別の改正操作を省略しているため、部分計画中の他候補は確定指摘として扱わない。'}
if __name__=='__main__':
 r=run(sys.argv[1]);Path(sys.argv[2]).write_text(json.dumps(r,ensure_ascii=False,indent=2));print(r['officialEqualityMovedPaths'],len(r['targetedBeforeFindings']),len(r['targetedCorrectedFindings']),r['otherPartialPlanCandidates'])
