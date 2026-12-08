"""Conservative sequential grammar combining bounded structural and text amendments."""
import importlib.util,re,json,sys
from pathlib import Path
def load(name):
    spec=importlib.util.spec_from_file_location(name,Path(__file__).with_name(name+'.py'))
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
r=load('amendment-renumber');c=r.c;T=r.T;J=r.J
def parse(text,prior=()):
    text=re.sub(r'\s+','',text);ops=[]
    while text:
        # Text changes first; repeated quoted replacements inherit the exact target.
        m=re.match(r'^('+T+r')(の見出し)?中',text)
        if m and text[m.end():].startswith('「'):
            p=r.resolve(m[1],prior);prior=p;heading=bool(m[2]);text=text[m.end():]
            while True:
                a=re.match(r'^「([^「」]+)」を「([^「」]*)」に(改める。|改め、|、)',text)
                if a:
                    ops.append(('replace',p,a[1],a[2],heading));text=text[a.end():]
                    if a[3]=='、':continue
                    break
                a=re.match(r'^「([^「」]+)」を削(る。|り、)',text)
                if a:
                    ops.append(('replace',p,a[1],'',heading));text=text[a.end():];break
                a=re.match(r'^「([^「」]+)」の(上|下)に「([^「」]+)」を加え(る。|、)',text)
                if a:
                    new=a[3]+a[1] if a[2]=='上' else a[1]+a[3]
                    ops.append(('replace',p,a[1],new,heading));text=text[a.end():];break
                raise ValueError('unsupported quoted operation')
            continue
        a=re.match(r'^('+T+r')を削(る。|り、)',text)
        if a:
            p=r.resolve(a[1],prior);ops.append(('delete',p));prior=p;text=text[a.end():];continue
        a=re.match(r'^('+T+r')を('+T+r')と(する。|し、)',text)
        if a:
            p=r.resolve(a[1],prior);q=r.resolve(a[2],p)
            if p[:-1]!=q[:-1] or p[-1][0]!=q[-1][0]:raise ValueError('non-sibling move')
            ops.append(('move',p,q));prior=p;text=text[a.end():];continue
        a=re.match(r'^('+T+r')から('+T+r')までを(['+J+r']+)(条|項|号)ずつ繰り(上|下)げ(る。|、)',text)
        if a:
            p=r.resolve(a[1],prior);q=r.resolve(a[2],p)
            k={'条':'Article','項':'Paragraph','号':'Item'}[a[4]]
            if p[:-1]!=q[:-1] or p[-1][0]!=k or q[-1][0]!=k or not p[-1][1].isdigit() or not q[-1][1].isdigit():raise ValueError('ambiguous span')
            lo,hi=int(p[-1][1]),int(q[-1][1]);delta=c.b.nums.num(a[3])*(1 if a[5]=='下' else -1)
            if not (0<lo<=hi and hi-lo<=10000 and lo+delta>=1 and delta):raise ValueError('invalid shift')
            ops.append(('shift',p,q,delta));prior=q;text=text[a.end():];continue
        a=re.match(r'^('+T+r')の次に次の一号を加える。([一二三四五六七八九十百]+)(.+。)$',text)
        if a:
            p=r.resolve(a[1],prior);q=p[:-1]+(('Item',str(c.b.nums.num(a[2]))),)
            ops.append(('add',p,q,a[3]));prior=p;text='';continue
        raise ValueError('unsupported command: '+text[:40])
    return ops,prior
def apply(state,ops):
    # Each underlying operation copies its input; originals stay unchanged on rejection.
    for op in ops:
        if op[0] in ('delete','move','shift'):state=r.apply(state,[op])
        else:state,_=c.apply(state,[op])
    return state
def parse_single_law_document(text, expected_title):
    """Single-law act with one unnumbered commencement provision, no extra annex."""
    compact=re.sub(r'\s+','',text)
    start=re.search(r'◎'+re.escape(expected_title)+r'の一部を改正する法律'+re.escape(expected_title)+r'（[^（）]+）の一部を次のように改正する。',compact)
    if not start:raise ValueError('unexpected title or multiple target')
    end=re.search(r'附則(.+?)（[^（）]*署名）$',compact[start.end():])
    if not end:raise ValueError('unsupported supplementary structure')
    main=compact[start.end():start.end()+end.start()]
    if '附則' in main or not re.fullmatch(r'この法律は、公布の日から施行する。',end[1]):raise ValueError('unsupported supplementary text')
    ops,_=parse(main)
    return ops,end[1]
def compare_single_document(before,after,text,amendment_label,expected_title):
    ops,supp=parse_single_law_document(text,expected_title)
    old=c.b.rev.inventory(before);expected=c.b.rev.inventory(after);actual=apply(old,ops)
    key=(('SupplProvision',amendment_label,1),(('Paragraph','1'),))
    if key in actual:raise ValueError('existing supplementary provision')
    actual[key]=[supp]
    diff=sorted(k for k in actual.keys()|expected.keys() if actual.get(k)!=expected.get(k))
    return {'operations':ops,'supplementaryProvision':amendment_label,'unmatchedAllPaths':len(diff),'inventoryPaths':len(expected),'differences':diff[:20]}
def compare(before,after,commands):
    ops=[];prior=()
    for text in commands:
        new,prior=parse(text,prior);ops+=new
    old=c.b.rev.inventory(before);expected=c.b.rev.inventory(after);actual=apply(old,ops)
    diff=[k for k in actual.keys()|expected.keys() if actual.get(k)!=expected.get(k)]
    touched={op[1][0] for op in ops}|{op[2][0] for op in ops if op[0] in ('move','shift','add')}
    return {'beforeRevision':before['revision_info']['law_revision_id'],'afterRevision':after['revision_info']['law_revision_id'],
            'operations':ops,'unmatchedMainPaths':sum(k[0][0]=='MainProvision' for k in diff),
            'unmatchedTouchedPaths':sum(k[0][0]=='MainProvision' and k[1][0] in touched for k in diff),
            'unmatchedAllPaths':len(diff),'differences':sorted(diff)[:20]}
if __name__=='__main__':
    if len(sys.argv)>1 and sys.argv[1]=='--single-document':
        before,after,doc,label,title,out=sys.argv[2:]
        a,b=(json.loads(Path(p).read_text()) for p in (before,after))
        result=compare_single_document(a,b,Path(doc).read_text(),label,title)
        result.update(beforeRevision=a['revision_info']['law_revision_id'],afterRevision=b['revision_info']['law_revision_id'])
    else:
        before,after,commands,out=sys.argv[1:]
        result=compare(*(json.loads(Path(p).read_text()) for p in (before,after,commands)))
    Path(out).write_text(json.dumps(result,ensure_ascii=False,indent=2));print({k:v for k,v in result.items() if k!='operations'})
