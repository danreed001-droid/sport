import json,numpy as np
from math import erf,sqrt
import collections
rng=np.random.default_rng(3)
REG={'nba':2880,'ncaab':2400,'nfl':3600,'cfb':3600}
def load(s):
    r=[json.loads(l) for l in open(s+'.jsonl')]
    if s=='ncaab': 
        h={x['id'] for x in r}; r+=[x for x in map(json.loads,open('ncaab2.jsonl')) if x['id'] not in h]
    return [x for x in r if x['tot'] and x['ev'] and x['ev'][-1][1:]==x['f']]
def grid(s):
    E=REG[s]
    return [E-x for x in ([0.01] if 0 else [])+[10,20,30,45,60,90,120,150,180,240,300,420,600]]+list(range(0,E-600,180 if s!='ncaab' else 150))
def at(ev,t):
    a=h=0
    for e in ev:
        if e[0]<=t: a,h=e[1],e[2]
        else: break
    return a,h
def rows(G,t,kind,span=None):
    X=[];y=[];c=[];ids=[]
    for i,g in enumerate(G):
        a,h=at(g['ev'],t)
        if kind=='tot': X.append([g['tot'],a+h,abs(a-h)]);y.append(sum(g['f'])-a-h);c.append(a+h);ids.append(i)
        else:
            if g['sp'] is None: continue
            for me,ot,f,P in((a,h,g['f'][0],(g['tot']+g['sp'])/2),(h,a,g['f'][1],(g['tot']-g['sp'])/2)):
                if span:
                    s0=at(g['ev'],span[0]);s1=at(g['ev'],span[1]);k=0 if f is g['f'][0] and me==a and P==(g['tot']+g['sp'])/2 else 1
                    X.append([P,me-s0[k],me-ot]);y.append(s1[k]-me)
                else: X.append([P,me,me-ot]);y.append(f-me)
                ids.append(i);c.append(X[-1][1])
    return np.array(X,float),np.array(y,float),np.array(ids)
def ols(X,y): return np.linalg.lstsq(X,y,rcond=None)[0]
Phi=lambda z:np.array([.5*(1+erf(v/sqrt(2))) for v in z])
def cv(X,y,ids,frac):
    pr=np.zeros(len(y)); sd=np.zeros(len(y))
    for k in range(5):
        te=ids%5==k; b=ols(X[~te],y[~te]); pr[te]=np.maximum(0,X[te]@b); sd[te]=np.std(y[~te]-X[~te]@b)
    lin=X[:,1]*(1-frac)/frac if frac>0 else X[:,0]
    return pr,sd,np.abs(y-pr).mean(),np.abs(y-lin).mean(),(y-lin).mean()
