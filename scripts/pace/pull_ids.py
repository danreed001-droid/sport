import json,subprocess,csv
from concurrent.futures import ThreadPoolExecutor as T
ds=['202511%02d'%d for d in (8,12,15,19,22,26,29)]+['202512%02d'%d for d in (3,6,10,13,17,20,30)]+['202601%02d'%d for d in (3,7,10,14,17,21,24,28,31)]+['202602%02d'%d for d in (4,7,11,14,18,21,25,28)]+['202603%02d'%d for d in (4,7)]
def g(d):
    try: j=json.loads(subprocess.run(['curl','-s','-m','20','--compressed',f'https://site.api.espn.com/apis/site/v2/sports/basketball/mens-college-basketball/scoreboard?dates={d}&groups=50&limit=400'],capture_output=True).stdout)
    except Exception: return []
    return [dict(game_id=e['id'],date=d) for e in j['events']]
with T(5) as x: r=[a for l in x.map(g,ds) for a in l]
print(len(r)); w=csv.DictWriter(open('extra.csv','w'),['game_id','date']); w.writeheader(); w.writerows(r)
