"""Small expression interpreter. No eval, exec, imports, attribute traversal or user I/O."""
import ast
import math
import operator
import random
import numpy as np
from .materials import COLUMNS

# Standard univariate primitives available to every project. No fitted estimators.
UNARY={name:getattr(np,name) for name in
       ('min','max','mean','sum','std','var','median','abs','log','sqrt','size')}
BINARY={name:getattr(np,name) for name in ('quantile','percentile')}
OPS={ast.Add:operator.add,ast.Sub:operator.sub,ast.Mult:operator.mul,ast.Div:operator.truediv,
     ast.BitAnd:operator.and_,ast.BitOr:operator.or_,ast.Lt:operator.lt,ast.LtE:operator.le,
     ast.Gt:operator.gt,ast.GtE:operator.ge,ast.Eq:operator.eq,ast.NotEq:operator.ne}
NAMES=set(COLUMNS)|{'all_'+k for k in COLUMNS}


class Expression:
    def __init__(self,source):
        if not isinstance(source,str) or len(source)>512:
            raise ValueError('Expression must be a short string')
        try:
            self.tree=ast.parse(source,mode='eval').body
        except SyntaxError:
            raise ValueError('Invalid Python expression: '+source[:128]) from None
        if len(list(ast.walk(self.tree)))>70:
            raise ValueError('Expression too complex')
        self.names=set()
        self.ops=self.parse(self.tree)
        if not self.names and source!='True':
            raise ValueError('Expression must refer to a data field')

    def parse(self,node):
        if isinstance(node,ast.Name) and node.id in NAMES:
            self.names.add(node.id)
            return ('field',node.id)
        if isinstance(node,ast.Constant) and isinstance(node.value,(int,float)) and abs(node.value)<=1e8:
            return ('literal',node.value)
        if isinstance(node,ast.UnaryOp) and isinstance(node.op,ast.USub):
            return ('neg',self.parse(node.operand))
        if isinstance(node,ast.BinOp) and type(node.op) in OPS:
            return ('op',OPS[type(node.op)],self.parse(node.left),self.parse(node.right))
        if isinstance(node,ast.Compare) and len(node.ops)==1 and type(node.ops[0]) in OPS:
            return ('op',OPS[type(node.ops[0])],self.parse(node.left),self.parse(node.comparators[0]))
        if isinstance(node,ast.Call) and not node.keywords:
            f=node.func
            a=node.args
            if isinstance(f,ast.Attribute) and isinstance(f.value,ast.Name) and f.value.id=='np':
                if f.attr in UNARY and len(a)==1:
                    return ('func',UNARY[f.attr],self.parse(a[0]))
                if f.attr in BINARY and len(a)==2 and isinstance(a[1],ast.Constant):
                    return ('func',BINARY[f.attr],self.parse(a[0]),self.parse(a[1]))
            if isinstance(f,ast.Name) and len(a)==2:
                if (f.id=='sample' and isinstance(a[0],ast.Name) and a[0].id in NAMES and
                    a[0].id.startswith('all_') and isinstance(a[1],ast.Constant)
                    and type(a[1].value)==int and 0<a[1].value<=1000000):
                    self.names.add(a[0].id)
                    return ('sample',a[0].id,a[1].value)
                if f.id=='percentileofscore':
                    return ('rank',self.parse(a[0]),self.parse(a[1]))
        raise ValueError('Unsupported operation '+ast.unparse(node)[:150])


class Runtime:
    def __init__(self,arr,seed):
        self.base={'all_'+k:arr[:,i] for i,k in enumerate(COLUMNS)}
        self.seed=seed
        self.draws={}
        self.sorted_refs={}

    def percentileofscore(self,ref,q):
        if np.ndim(ref)!=1 or len(ref)==0:
            raise ValueError('Need a nonempty reference distribution')
        cacheable=any(ref is x for x in self.base.values()) or any(ref is x for x in self.draws.values())
        if cacheable:
            if id(ref) not in self.sorted_refs:
                self.sorted_refs[id(ref)]=np.sort(ref)
            data=self.sorted_refs[id(ref)]
        else:
            data=np.sort(ref)
        a=np.searchsorted(data,q,'left')
        b=np.searchsorted(data,q,'right')
        return (a+b+(a<b))*(50./len(data))

    def apply(self,expr,rows):
        def visit(op):
            kind=op[0]
            if kind=='field':
                name=op[1]
                return self.base[name] if name in self.base else rows[:,COLUMNS.index(name)]
            if kind=='literal': return op[1]
            if kind=='neg': return -visit(op[1])
            if kind in ('op','func'): return op[1](*(visit(o) for o in op[2:]))
            if kind=='rank': return self.percentileofscore(visit(op[1]),visit(op[2]))
            if kind=='sample':
                key=op[1:]
                if key not in self.draws:
                    data=self.base[op[1]]
                    ix=random.Random(self.seed).sample(range(len(data)),op[2])
                    self.draws[key]=data[ix]
                return self.draws[key]
            raise ValueError(kind)
        return visit(expr.ops)

    def value(self,expr,rows):
        ans=self.apply(expr,rows)
        if np.ndim(ans) or not math.isfinite(ans):
            raise ValueError('Expected a finite scalar per group')
        return float(ans)


def validate(program,contract,docs,complete=True):
    if program['group'] not in COLUMNS:
        raise ValueError('Invalid grouping variable')
    start,stop=program['start'],program['stop']
    if not (type(start)==type(stop)==int and 1<=start<=stop<=100):
        raise ValueError('Require a bounded integer domain')
    flt=Expression(program['filter'])
    if flt.names - set(COLUMNS):
        raise ValueError("Predicate must use local columns")
    items=program['series']
    if not 1<=len(items)<=12:
        raise ValueError('Series count out of range')
    prim=[]
    signatures=set()
    for line in items:
        metric=line['metric']
        if metric not in contract or line['role'] not in ('primary','alternative','sensitivity'):
            raise ValueError('Invalid metric or role')
        if line['role']=='primary': prim.append(metric)
        expr=Expression(line['expr'])
        if not expr.names & set(COLUMNS):
            raise ValueError('Statistic must use a group variable')
        sig=(metric,ast.dump(expr.tree))
        if sig in signatures: raise ValueError('Duplicate expression for '+metric)
        signatures.add(sig)
        if not line['basis'] or set(line['basis'])-set(docs['article'])-set(docs['implementation']):
            raise ValueError('Invalid evidence for '+line['label'])
        if not (isinstance(line['label'],str) and 0<len(line['label'])<=120):
            raise ValueError('Invalid label')
    if sorted(prim)!=sorted(contract):
        raise ValueError('One primary expression required per output')
    bs=program['bootstrap']
    if bs is not None and not (0<bs['fraction']<=1 and type(bs['repeats'])==int and
                             1<=bs['repeats']<=200 and 0<bs['level']<1):
        raise ValueError('Invalid bootstrap budget')
    if complete:
        for line in items:
            if line['role']!='primary': continue
            tree=Expression(line['expr']).tree
            calls=[x for x in ast.walk(tree) if isinstance(x,ast.Call)]
            if any(isinstance(c.func,ast.Name) and c.func.id=='sample' for c in calls):
                class Census(ast.NodeTransformer):
                    def visit_Call(self,x):
                        if isinstance(x.func,ast.Name) and x.func.id=='sample':
                            return x.args[0]
                        return self.generic_visit(x)
                target=Census().visit(tree)
                if (line['metric'],ast.dump(target)) not in signatures:
                    raise ValueError('Missing required full-population counterpart for a sampled primary statistic')
    return True

