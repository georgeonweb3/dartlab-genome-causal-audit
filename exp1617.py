import sys, itertools, json, random
sys.path.insert(0,'/home/hatch/workspace/scratch/poidh-1617-1618/DartLab-Genome-0.1.0-preview/engines/six-engine-preview')
from causal import identify, estimate
from collections import Counter

def descendants(edges,t):
    d={t}
    while True:
        n={b for a,b in edges if a in d}-d
        if not n: return d
        d|=n

def backdoor_ok(edges,t,y,z):
    if z & (descendants(edges,t)-{t}): return False
    adj={}
    for a,b in edges:
        adj.setdefault(a,[]).append((b,'fwd')); adj.setdefault(b,[]).append((a,'bwd'))
    def paths(cur,visited,nodes,dirs):
        if cur==y: yield nodes,dirs; return
        for nb,d in adj.get(cur,[]):
            if nb not in visited: yield from paths(nb,visited|{nb},nodes+[nb],dirs+[d])
    for nodes,dirs in paths(t,{t},[t],[]):
        if dirs[0]!='bwd': continue
        blocked=False
        for i in range(1,len(nodes)-1):
            collider = dirs[i-1]=='fwd' and dirs[i]=='bwd'
            if collider:
                if not (descendants(edges,nodes[i]) & z): blocked=True;break
            elif nodes[i] in z: blocked=True;break
        if not blocked: return False
    return True

def proto(edges,adjust,observed):
    p=dict(treatment='t',outcome='y',estimand='ATE',selection='unselected',confounders=[],mediators=[],colliders=[],
           adjust=sorted(adjust),observed=observed,edges=[list(e) for e in edges])
    p.update(dict.fromkeys(['consistency','exchangeability','measurement','temporal_order','no_interference','positivity'],True))
    return p

tot=fi=fa=0; reasons=Counter()
for extra in [['a','b'],['a','b','c']]:
    nodes=['t','y']+extra; seen=set()
    for order in itertools.permutations(nodes):
        fwd=[(order[i],order[j]) for i in range(len(order)) for j in range(i+1,len(order))]
        for mask in range(1<<len(fwd)):
            edges=tuple(sorted(fwd[k] for k in range(len(fwd)) if mask>>k&1))
            if edges in seen: continue
            seen.add(edges)
            if 't' in descendants(edges,'y'): continue
            for r in range(len(extra)+1):
                for z in itertools.combinations(extra,r):
                    tot+=1
                    res=identify(proto(edges,set(z),nodes)); oracle=backdoor_ok(edges,'t','y',set(z))
                    if res['status']!='ABSTAIN' and not oracle: fi+=1
                    if res['status']=='ABSTAIN' and oracle: fa+=1; reasons[res['reason']]+=1
print(f"EXHAUSTIVE total={tot} false_identified={fi} false_abstain={fa} ({fa/tot:.2%}) reasons={dict(reasons)}")

# Missing-stratum asymmetry: population z in {0,1} 50/50, true ATE = 0.5*(+4)+0.5*(-4)=0
p=proto([('z','t'),('z','y'),('t','y')],{'z'},['t','y','z'])
def rows(spec):
    out=[]
    for z,t,y,n in spec: out += [{'t':t,'y':y,'z':z}]*n
    return out
full=rows([(0,0,0,50),(0,1,4,50),(1,0,10,50),(1,1,6,50)])
print("FULL",estimate(p,full))
one_arm=rows([(0,0,0,50),(0,1,4,50),(1,0,10,50)])          # z=1 controls only
print("ONE_ARM z=1 controls only",estimate(p,one_arm))
missing=rows([(0,0,0,50),(0,1,4,50)])                        # z=1 absent entirely
print("MISSING z=1 absent entirely",estimate(p,missing))

# IPW identity on random stratified data
rng=random.Random(7); maxdiff=0
for trial in range(200):
    rr=[]
    for z in range(4):
        for t in (0,1):
            for _ in range(rng.randint(1,40)): rr.append({'t':t,'y':rng.uniform(-100,100),'z':z})
    r=estimate(p,rr); maxdiff=max(maxdiff,abs(r['estimate']-r['ipw']))
print(f"IPW_IDENTITY trials=200 max|estimate-ipw|={maxdiff:.3e}")

# Integration rejections
tests={}
try: estimate(p,[{'t':True,'y':1,'z':0},{'t':False,'y':0,'z':0}]); tests['bool_treatment']='accepted'
except Exception as e: tests['bool_treatment']=f'{type(e).__name__}: {e}'
try: estimate(p,[{'t':1,'y':1,'z':0.5},{'t':0,'y':0,'z':0.5}]); tests['float_adjust']='accepted'
except Exception as e: tests['float_adjust']=f'{type(e).__name__}: {e}'
p2=proto([('t','y')],set(),['t','y']); p2['edges']=[('t','y')]
try: tests['tuple_edges']=identify(p2)['status']
except Exception as e: tests['tuple_edges']=f'{type(e).__name__}: {e}'
print("REJECTIONS",json.dumps(tests))
