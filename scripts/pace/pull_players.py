# player events: [t, pid, pts, reb, ast, 3pm] + box finals
import csv,json,subprocess,sys
from concurrent.futures import ThreadPoolExecutor as T
exec(open(__file__.replace('pull_players','pull')).read().split('def one(a):')[0])
sp=sys.argv[1]; path,NP,L,_=SP[sp]
ids=[json.loads(l)['id'] for l in open(sys.argv[2])][:int(sys.argv[3])]
def one(i):
    try:
        d=json.loads(subprocess.run(['curl','-s','-m','25','--compressed',f'https://site.api.espn.com/apis/site/v2/sports/{path}/summary?event={i}'],capture_output=True).stdout)
        ev=[];pa=0
        for p in d['plays']:
            q=p['period']['number'];ck=sec(p['clock']['displayValue']);t=(q-1)*L+(L-ck) if q<=NP else NP*L+(q-NP-1)*300+300-ck
            P=[x['athlete']['id'] for x in p.get('participants') or []]; tx=(p.get('text') or '').lower(); ty=p['type']['text'].lower(); s=p['awayScore']+p['homeScore']
            if s!=pa and P:
                v=s-pa; ev.append([round(t),P[0],v,0,0,1 if v==3 else 0])
                if len(P)>1 and 'assist' in tx: ev.append([round(t),P[1],0,0,1,0])
            elif 'rebound' in ty and P: ev.append([round(t),P[0],0,1,0,0])
            pa=s
        box={}
        for t in d['boxscore']['players']:
            st=t['statistics'][0]
            for a in st['athletes']:
                if a['stats']:
                    z=dict(zip(st['names'],a['stats'])); box[a['athlete']['id']]=[z['MIN'],int(z['PTS']),int(z['REB']),int(z['AST']),int(z['3PT'].split('-')[0]),1 if a.get('starter') else 0]
        return dict(id=i,ev=ev,box=box)
    except Exception as e: return None
with T(4) as x, open(sys.argv[2].replace('.jsonl','_p.jsonl'),'w') as o:
    n=0
    for g in x.map(one,ids):
        if g: o.write(json.dumps(g)+'\n');n+=1
print(sp,'players',n)
