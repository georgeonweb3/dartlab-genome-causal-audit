import sys, itertools, random, math
sys.path.insert(0,'/home/hatch/workspace/scratch/poidh-1617-1618/DartLab-Genome-0.1.0-preview/engines/six-engine-preview')
from causal import identify, estimate
from collections import defaultdict

def proto(edges,adjust,observed):
    p=dict(treatment='t',outcome='y',estimand='ATE',selection='unselected',confounders=[],mediators=[],colliders=[],
           adjust=sorted(adjust),observed=observed,edges=[list(e) for e in edges])
    p.update(dict.fromkeys(['consistency','exchangeability','measurement','temporal_order','no_interference','positivity'],True))
    return p

def strat_ate(rows,covs):
    strata=defaultdict(lambda:[[],[]])
    for r in rows: strata[tuple(r[c] for c in covs)][r['t']].append(r['y'])
    if any(not a or not b for a,b in strata.values()): return None
    return sum((len(a)+len(b))*(sum(b)/len(b)-sum(a)/len(a)) for a,b in strata.values())/len(rows)

def engine_guided(rows,edges,observed,covs):
    # agent searches adjustment subsets smallest-first, engine validates; abstain if none identified
    for r in range(len(covs)+1):
        for z in itertools.combinations(covs,r):
            p=proto(edges,set(z),observed)
            if identify(p)['status']!='ABSTAIN':
                res=estimate(p,rows)
                return (res.get('estimate'), list(z)) if res['status']!='ABSTAIN' else (None,list(z))
    return None,None

# Each scenario: edges, observed, covariates agent can see, DGP(rng,n)->rows, true ATE
def bern(rng,p): return 1 if rng.random()<p else 0
scen={}
def confounder(rng,n):
    rows=[]
    for _ in range(n):
        z=bern(rng,.5); t=bern(rng,.8 if z else .2); y=2*t+6*z+rng.gauss(0,1)
        rows.append({'t':t,'y':y,'z':z})
    return rows
scen['confounder'] = ([('z','t'),('z','y'),('t','y')],['t','y','z'],['z'],confounder,2.0)
def mediator(rng,n):
    rows=[]
    for _ in range(n):
        t=bern(rng,.5); m=bern(rng,.9 if t else .1); y=1*t+3*m+rng.gauss(0,1)
        rows.append({'t':t,'y':y,'m':m})
    return rows
scen['mediator'] = ([('t','m'),('m','y'),('t','y')],['t','y','m'],['m'],mediator,1+3*.8)
def collider(rng,n):
    rows=[]
    for _ in range(n):
        t=bern(rng,.5); u=bern(rng,.5); y=2*t+6*u+rng.gauss(0,1); c=bern(rng,.95 if (t or u) else .05)
        rows.append({'t':t,'y':y,'c':c})
    return rows
scen['collider'] = ([('t','c'),('u','c'),('u','y'),('t','y')],['t','y','c'],['c'],collider,2.0)
def mgraph(rng,n):
    rows=[]
    for _ in range(n):
        u1=bern(rng,.5); u2=bern(rng,.5); t=bern(rng,.85 if u1 else .15)
        y=2*t+6*u2+rng.gauss(0,1); z=1 if (u1 or u2) else 0
        rows.append({'t':t,'y':y,'z':z})
    return rows
scen['m_graph'] = ([('u1','t'),('u1','z'),('u2','z'),('u2','y'),('t','y')],['t','y','z'],['z'],mgraph,2.0)
def simpson(rng,n):
    rows=[]
    for _ in range(n):
        z=bern(rng,.5); t=bern(rng,.9 if z else .1); y=-1*t+10*z+rng.gauss(0,1)
        rows.append({'t':t,'y':y,'z':z})
    return rows
scen['simpson'] = ([('z','t'),('z','y'),('t','y')],['t','y','z'],['z'],simpson,-1.0)
def unobs(rng,n):
    rows=[]
    for _ in range(n):
        u=bern(rng,.5); t=bern(rng,.85 if u else .15); y=2*t+6*u+rng.gauss(0,1); z=bern(rng,.5)
        rows.append({'t':t,'y':y,'z':z})
    return rows
scen['unobserved_conf'] = ([('u','t'),('u','y'),('t','y'),('z','y')],['t','y','z'],['z'],unobs,2.0)

SEEDS=200; N=2000
print(f"{'scenario':16} {'true':>5} | {'unadj RMSE/sign%':>18} | {'adjust-all RMSE/sign%':>22} | {'engine RMSE/sign%/cov%':>24} engine_z")
for name,(edges,obs,covs,dgp,true) in scen.items():
    errs={'unadj':[],'all':[],'eng':[]}; sign={'unadj':0,'all':0,'eng':0}; cov=0; ez=None
    for s in range(SEEDS):
        rng=random.Random(1000+s); rows=dgp(rng,N)
        ests={'unadj':strat_ate(rows,[]),'all':strat_ate(rows,covs)}
        e,ez=engine_guided(rows,edges,obs,covs); ests['eng']=e
        if e is not None: cov+=1
        for k,v in ests.items():
            if v is not None:
                errs[k].append(v-true)
                if (v>0)!=(true>0): sign[k]+=1
    def rmse(k): return math.sqrt(sum(e*e for e in errs[k])/len(errs[k])) if errs[k] else float('nan')
    print(f"{name:16} {true:5.2f} | {rmse('unadj'):8.3f} {sign['unadj']/SEEDS:7.1%}   | {rmse('all'):10.3f} {sign['all']/SEEDS:7.1%}     | {rmse('eng'):8.3f} {sign['eng']/max(cov,1):7.1%} {cov/SEEDS:6.1%}  {ez}")
