import json,urllib.request,os,time
from concurrent.futures import ThreadPoolExecutor
def get(yw):
    y,w=yw;p=f"raw/anw_{y}_{w}.json"
    if os.path.exists(p): return
    req=urllib.request.Request(f"https://api.actionnetwork.com/web/v2/scoreboard/ncaaf?period=game&bookIds=15,30&division=FBS&season={y}&week={w}&seasonType=reg",headers={'User-Agent':'Mozilla/5.0'})
    for i in range(3):
        try: j=json.load(urllib.request.urlopen(req,timeout=40)); json.dump(j,open(p,'w')); return
        except Exception as e: err=str(e); time.sleep(3)
    print('fail',y,w,err)
with ThreadPoolExecutor(4) as ex: list(ex.map(get,[(y,w) for y in range(2021,2027) for w in range(0,17)]))
for y in range(2021,2027):
    tot=withp=0
    for w in range(0,17):
        p=f"raw/anw_{y}_{w}.json"
        if not os.path.exists(p): continue
        for g in json.load(open(p)).get('games',[]):
            tot+=1
            sp=g.get('markets',{}).get('15',{}).get('event',{}).get('spread',[])
            if any(o.get('bet_info',{}).get('tickets',{}).get('percent',0) for o in sp): withp+=1
    print(y,tot,withp)
