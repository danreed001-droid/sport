import json,sys,collections,numpy as np
from base import *
Q=[.01,.03,.07,.15,.25,.35,.5,.65,.75,.85,.93,.97,.99]
ST={'points':[0],'rebounds':[1],'assists':[2],'threes':[3],'pra':[0,1,2],'pr':[0,1],'pa':[0,2],'ra':[1,2]}

from math import lgamma
JUMP={'nfl':None,'cfb':None}
def jumps(s):
    c=collections.Counter()
    for g in load(s):
        p=0
        for e in g['ev']: c[e[1]+e[2]-p]+=1; p=e[1]+e[2]
    n=sum(c[k] for k in(2,3,6,7,8)); return {k:c[k]/n for k in(2,3,6,7,8)}
WH=sys.argv[1]; F=jumps(WH) if WH in JUMP else {1:1.}; M1=sum(k*v for k,v in F.items()); M2=sum(k*k*v for k,v in F.items())
if len(F)>1: print('score sizes',{k:round(v,3) for k,v in F.items()})
def nbcdf(mu,var,K=None):
    """P(points left <= k), k=0..: a gamma-Poisson number of scores, each worth F; Panjer's recursion"""
    mu=np.maximum(mu,.02); m=mu/M1; vn=(var-(M2-M1*M1)*m)/(M1*M1); phi=np.maximum(vn/m,1.02); r=m/(phi-1); q=(phi-1)/phi
    K=K or int(np.max(mu+8*np.sqrt(np.maximum(var,mu))))+12
    g=np.zeros((len(mu),K)); g[:,0]=phi**-r
    for k in range(1,K):
        for j,f in F.items():
            if j<=k: g[:,k]+=(q+(r-1)*q*j/k)*f*g[:,k-j]
    return np.cumsum(g,1)
def vfit(p,r2):
    p=np.maximum(p,.02); A=np.c_[p,p*p]; w=1/(p+.3); b=np.linalg.lstsq(A*w[:,None],r2*w,rcond=None)[0]
    if b[1]<0: b=np.r_[(r2.sum()/p.sum()),0.]
    if b[0]<.3: b=np.r_[.3,max(0,(r2.sum()-.3*p.sum())/(p*p).sum())]
    return b
def model(X,y,ids,cvk=5):
    P=np.zeros(len(y)); V=np.zeros(len(y))
    for k in range(cvk):
        te=ids%cvk==k; b=ols(X[~te],y[~te]); tr=np.maximum(0.02,X[~te]@b); v=vfit(tr,(y[~te]-tr)**2); P[te]=np.maximum(0.02,X[te]@b); V[te]=v[0]*P[te]+v[1]*P[te]**2
    b=ols(X,y); tr=np.maximum(.02,X@b); return b,vfit(tr,(y-tr)**2),P,V
def report(name,res):
    cal=collections.defaultdict(list); late=collections.defaultdict(list); e1=e2=n=0
    for t,fr,X,y,P,V in res:
        if fr<=0: continue
        C=nbcdf(P,V); med=(C<.5).sum(1); lin=X[:,1]*(1-fr)/fr; e1+=np.abs(y-med).sum(); e2+=np.abs(y-lin).sum(); n+=len(y); K=C.shape[1]
        for u in(.06,.18,.32,.5,.68,.82,.94):
            k=np.minimum((C<u).sum(1),K-1); p=1-C[np.arange(len(y)),k]
            for a,b in zip(p,y>k): cal[min(9,int(a*10))].append((a,b)); (late[min(4,int(a*5))].append((a,b)) if fr>.9 else 0)
    f=lambda c:' '.join('%d→%d'%(100*np.mean([a for a,_ in v]),100*np.mean([b for _,b in v])) for k,v in sorted(c.items()) if len(v)>150)
    print('%-16s off by %.2f vs straight %.2f |'%(name,e1/n,e2/n),f(cal),'| last 10%:',f(late))
out={}
def pack(o,t,b,q): o.append([int(t)]+[round(float(x),4) for x in b]+[round(float(x),4) for x in q])
WH=sys.argv[1]
for s in ([WH] if WH in REG else []):
    G=load(s); E=REG[s]; out[s]={}
    for kind in('tot','team'):
        res=[];o=[]
        for t in sorted(set(int(x) for x in grid(s))):
            X,y,ids=rows(G,t,kind)
            if t==0: X=X[:,:1]
            b,q,P,QS=model(X,y,ids)
            if t==0: b=np.r_[b,0,0]; X=np.c_[X,np.zeros((len(y),2))]
            pack(o,t,b,q); res.append((t,t/E,X,y,P,QS))
        out[s][kind]=o; report(s+' '+kind,res)
    half=E//2; spans={'team_h1':(0,half),'team_h2':(half,99999)}
    if s!='ncaab': spans['team_q1']=(0,E//4)
    for k,(a,z) in spans.items():
        L=min(z,E)-a; res=[];o=[]
        for t in sorted({a+int(L*f) for f in(0,.1,.2,.3,.4,.5,.6,.7,.8,.9,.95,.98)}):
            X,y,ids=rows(G,t,'team',(a,z)); z0=t==a and a==0
            if z0: X=X[:,:1]
            if t==a and a>0: X[:,1]=0
            b,q,P,QS=model(X,y,ids)
            if z0: b=np.r_[b,0,0]; X=np.c_[X,np.zeros((len(y),2))]
            pack(o,t,b,q); res.append((t,(t-a)/L,X,y,P,QS))
        out[s][k]=o; report(s+' '+k,res)
for s,fs in (x for x in(('nba',['nba_p.jsonl']),('ncaab',['ncaab_p.jsonl','ncaab2_p.jsonl'])) if WH==x[0]+'p'):
    by={g['id']:g for g in load(s)}; E=REG[s]; PL={}; out[s]={}
    for f in fs:
        for l in open(f): g=json.loads(l); PL[g['id']]=g
    PL=[g for g in PL.values() if g['id'] in by]
    seas=lambda g: (lambda d:d[:4] if d.replace('-','')[4:6]>='07' else str(int(d[:4])-1))(by[g['id']]['d'])
    tot=collections.defaultdict(lambda:np.zeros(5))
    for g in PL:
        for p,b in g['box'].items():
            if b[0] not in('0','0:00'): tot[(seas(g),p)]+=np.r_[b[1:5],1]
    need=6 if s=='nba' else 4; rec=[]
    for i,g in enumerate(PL):
        pe=collections.defaultdict(list)
        for e in g['ev']: pe[e[1]].append(e)
        for p,b in g['box'].items():
            T_=tot[(seas(g),p)]
            if b[0] in('0','0:00') or T_[4]<=need: continue
            f=np.array([sum(e[k] for e in pe[p]) for k in(2,3,4,5)],float)
            if abs(f[0]-b[1])>0: continue
            rec.append((i,(T_[:4]-np.array(b[1:5]))/(T_[4]-1),f,pe[p],by[g['id']]['ev']))
    print(s,'player games',len(rec))
    ts=[t for t in sorted(set(int(x) for x in grid(s))) if t%(360 if s=='nba' else 300)==0 or E-t in(20,60,120,300)]
    cur={t:np.array([[sum(e[k] for e in r[3] if e[0]<=t) for k in(2,3,4,5)] for r in rec],float) for t in ts}
    mar={t:np.array([(lambda z:abs(z[0]-z[1]))(at(r[4],t)) for r in rec],float) for t in ts}
    av=np.array([r[1] for r in rec]); fin=np.array([r[2] for r in rec]); ids=np.array([r[0] for r in rec])
    for st,c in ST.items():
        A=av[:,c].sum(1); m={'points':4,'rebounds':2,'assists':1.5,'threes':.7,'pra':7,'pr':6,'pa':5,'ra':3}[st]; k=A>=m; res=[];o=[]
        for t in ts:
            X=np.c_[A,cur[t][:,c].sum(1),mar[t]][k]; y=(fin[:,c].sum(1)-cur[t][:,c].sum(1))[k]; z0=t==0
            if z0: X=X[:,:1]
            b,q,P,QS=model(X,y,ids[k])
            if z0: b=np.r_[b,0,0]; X=np.c_[X,np.zeros((len(y),2))]
            pack(o,t,b,q); res.append((t,t/E,X,y,P,QS))
        out[s][st]=o; report(s+' '+st,res)
json.dump(out,open('pace_'+WH+'.json','w'),separators=(',',':')); import os; print(os.path.getsize('pace_'+WH+'.json')//1000,'KB')
