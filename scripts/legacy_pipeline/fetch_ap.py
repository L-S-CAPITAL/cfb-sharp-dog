import json,urllib.request,os
ap={}
for y in range(2021,2027):
    for w in range(1,17):
        f=f"raw/ap_{y}_{w}.json"
        if not os.path.exists(f):
            try: d=json.load(urllib.request.urlopen(f"https://sports.core.api.espn.com/v2/sports/football/leagues/college-football/seasons/{y}/types/2/weeks/{w}/rankings/1",timeout=30))
            except Exception as e: print(y,w,e); continue
            json.dump(d,open(f,'w'))
        d=json.load(open(f))
        ap[f"{y}_{w}"]={r['team']['$ref'].split('/teams/')[1].split('?')[0]:r['current'] for r in d['ranks']}
        print(y,w,d.get('name'),d.get('date'),len(ap[f"{y}_{w}"]))
json.dump(ap,open('ap.json','w'))
