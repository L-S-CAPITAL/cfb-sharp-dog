import json,urllib.request,os,time
os.makedirs('raw',exist_ok=True)
def get(u,f):
    if os.path.exists(f): return json.load(open(f))
    for i in range(3):
        try:
            d=json.load(urllib.request.urlopen(u,timeout=30)); json.dump(d,open(f,'w')); return d
        except Exception as e: print('err',u,e); time.sleep(2)
for y in range(2021,2027):
    for w in range(1,17):
        d=get(f"https://site.api.espn.com/apis/site/v2/sports/football/college-football/scoreboard?dates={y}&seasontype=2&week={w}&groups=80&limit=400",f"raw/sb_{y}_{w}.json")
        print(y,w,len(d.get('events',[])) if d else None)
