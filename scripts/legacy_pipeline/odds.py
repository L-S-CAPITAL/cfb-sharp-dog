import json,urllib.request,os,time
from concurrent.futures import ThreadPoolExecutor
c=json.load(open('cand.json'))
def f(r):
    p=f"raw/odds_{r['id']}.json"
    if os.path.exists(p): return
    for i in range(3):
        try:
            d=json.load(urllib.request.urlopen(f"https://sports.core.api.espn.com/v2/sports/football/leagues/college-football/events/{r['id']}/competitions/{r['id']}/odds?limit=50",timeout=30));json.dump(d,open(p,'w'));return
        except Exception as e: time.sleep(2)
    print('fail',r['id'])
with ThreadPoolExecutor(8) as ex: list(ex.map(f,c))
from collections import Counter
cnt=Counter()
for r in c:
    d=json.load(open(f"raw/odds_{r['id']}.json"))
    cnt[r['season']+':'+','.join(sorted(set(i['provider']['name'] for i in d['items'])))]+=1
for k,v in sorted(cnt.items()): print(v,k)
