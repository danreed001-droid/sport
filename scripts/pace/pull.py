import csv,json,subprocess,sys,random,os
from concurrent.futures import ThreadPoolExecutor as T
R=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','data','raw','')
SP={'nba':('basketball/nba',4,720,99999),'ncaab':('basketball/mens-college-basketball',2,1200,2200),'nfl':('football/nfl',4,900,99999),'cfb':('football/college-football',4,900,1300)}
def num(x):
    try: return float(x)
    except Exception: return None
def sec(c):
    p=str(c).split(':')
    return float(p[0])*60+float(p[1]) if len(p)==2 else float(p[0])
def one(a):
    sp,r=a; path,np_,L,_=SP[sp]
    for _ in range(3):
        try:
            d=json.loads(subprocess.run(['curl','-s','-m','25','--compressed',f'https://site.api.espn.com/apis/site/v2/sports/{path}/summary?event={r["game_id"]}'],capture_output=True).stdout); break
        except Exception: d=None
    if not d: return None
    try:
        c=d['header']['competitions'][0]
        if not c['status']['type']['completed']: return None
        fs={x['homeAway']:int(x['score']) for x in c['competitors']}
        ev=[]; pl=[]; pa=ph=0
        for p in (d.get('plays') if sp in('nba','ncaab') else d.get('scoringPlays')) or []:
            q=p['period']['number']; ck=sec(p['clock']['displayValue'])
            t=(q-1)*L+(L-ck) if q<=np_ else np_*L+(q-np_-1)*(300 if L!=900 else 600)+((300 if L!=900 else 600)-ck)
            A,H=int(p['awayScore']),int(p['homeScore'])
            if A+H!=pa+ph:
                ev.append([round(t,1),A,H])
                if sp=='nba' and p.get('participants'): pl.append([round(t,1),p['participants'][0]['athlete']['id'],A+H-pa-ph])
                pa,ph=A,H
        tot=num(r.get('total_close')) or num(r.get('total_open')); spr=num(r.get('spread_close'))
        if spr is None: spr=num(r.get('spread_open'))
        if tot is None:
            for k in d.get('pickcenter') or []:
                if k.get('overUnder'): tot=k['overUnder']; spr=k.get('spread'); break
        return dict(id=r['game_id'],d=r['date'],tot=tot,sp=spr,f=[fs['away'],fs['home']],ev=ev,pl=pl)
    except Exception as e: return None
sp=sys.argv[1]; rows=list({r['game_id']:r for r in csv.DictReader(open(sys.argv[2] if len(sys.argv)>2 else R+sp+'_lines.csv'))}.values())
if sp=='ncaab' and len(sys.argv)<3: rows=[r for r in rows if r.get('total_close') or r.get('total_open')] or rows
random.seed(7); random.shuffle(rows); rows=rows[:SP[sp][3]]
with T(5) as x, open(sys.argv[3] if len(sys.argv)>3 else sp+'.jsonl','w') as o:
    n=0
    for g in x.map(one,[(sp,r) for r in rows]):
        if g: o.write(json.dumps(g)+'\n'); n+=1
print(sp,len(rows),n)
