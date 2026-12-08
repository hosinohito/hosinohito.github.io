"""Conservative amendment parser for explicit deletion, renumbering and bounded shifts.
Operates on provision inventories (not full XML). Unsupported syntax fails atomically.
"""
import copy,re,importlib.util
from pathlib import Path
spec=importlib.util.spec_from_file_location("compound",Path(__file__).with_name("amendment-compound.py"))
c=importlib.util.module_from_spec(spec);spec.loader.exec_module(c)
T=c.token
J=c.J
def resolve(token,previous):
    # Explicit sibling shorthand inherits only the parent of the same level.
    if re.fullmatch(c.U,token) and not token.startswith("同"):
        kind={'条':'Article','項':'Paragraph','号':'Item'}[re.fullmatch(c.U,token)[2]]
        depth=('Article','Paragraph','Item').index(kind)
        if len(previous)<depth:raise ValueError("missing parent")
        if depth:
            m=re.fullmatch(c.U,token)
            n='_'.join(str(c.b.nums.num(x)) for x in [m[1],*re.findall(r'の(['+J+r']+)',m[3])])
            return previous[:depth]+((kind,n),)
    return c.path(token,previous)
def parse(text):
    text=re.sub(r'\s+','',text);ops=[];prior=()
    while text:
        m=re.match(r'^('+T+r')を削(る。|り、)',text)
        if m:
            p=resolve(m[1],prior);ops.append(("delete",p));prior=p;text=text[m.end():];continue
        m=re.match(r'^('+T+r')を('+T+r')と(する。|し、)',text)
        if m:
            p=resolve(m[1],prior);q=resolve(m[2],p)
            if len(p)!=len(q) or p[:-1]!=q[:-1]:raise ValueError("non-sibling move")
            ops.append(("move",p,q));prior=p;text=text[m.end():];continue
        m=re.match(r'^('+T+r')から('+T+r')までを(['+J+r']+)(条|項|号)ずつ繰り(上|下)げ(る。|、)',text)
        if m:
            p=resolve(m[1],prior);q=resolve(m[2],p)
            k={'条':'Article','項':'Paragraph','号':'Item'}[m[4]]
            if p[:-1]!=q[:-1] or p[-1][0]!=k or q[-1][0]!=k or not p[-1][1].isdigit() or not q[-1][1].isdigit():raise ValueError("ambiguous span")
            lo,hi=int(p[-1][1]),int(q[-1][1]);delta=c.b.nums.num(m[3])*(1 if m[5]=='下' else -1)
            if not 0<lo<=hi or hi-lo>10000 or lo+delta<1 or not delta:raise ValueError("invalid shift")
            ops.append(("shift",p,q,delta));prior=q;text=text[m.end():];continue
        raise ValueError("unsupported command: "+text[:45])
    return ops
def apply(state,ops):
    state=copy.deepcopy(state)
    def located(p):
        keys=[k for k,v in state.items() if k[0][0]=='MainProvision' and k[1]==p and len(v)==1]
        if len(keys)!=1:raise ValueError("nonunique source")
        return keys[0]
    for op in ops:
        kind,p,*args=op;scope=located(p)[0]
        if kind=='delete':
            for k in list(state):
                if k[0]==scope and k[1][:len(p)]==p:del state[k]
            continue
        if kind=='move':pairs=[(p,args[0])]
        elif kind=='shift':
            q,delta=args;tag=p[-1][0];lo,hi=int(p[-1][1]),int(q[-1][1]);parent=p[:-1]
            # Refuse branching-number siblings in the shifted interval; their placement needs explicit instructions.
            for s,path in state:
                if s==scope and len(path)>len(parent) and path[:len(parent)]==parent and path[len(parent)][0]==tag:
                    n=path[len(parent)][1]
                    if '_' in n and lo<=int(n.split('_')[0])<=hi:raise ValueError("branch number in span")
            pairs=[(parent+((tag,str(i)),),parent+((tag,str(i+delta)),)) for i in range(lo,hi+1)]
        else:raise ValueError("unsupported operation")
        mapping={}
        for src,dst in pairs:
            if located(src)[0]!=scope:raise ValueError("scope mismatch")
            for key in state:
                if key[0]==scope and key[1][:len(src)]==src:
                    mapping[key]=(scope,dst+key[1][len(src):])
        if len(set(mapping.values()))!=len(mapping) or any(k in state and k not in mapping for k in mapping.values()):raise ValueError("destination occupied")
        vals={v:state[k] for k,v in mapping.items()}
        for k in mapping:del state[k]
        state.update(vals)
    return state
