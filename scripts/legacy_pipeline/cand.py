import json,glob,datetime as dt
BB={'333':'Alabama','194':'Ohio State','130':'Michigan','251':'Texas','201':'Oklahoma','30':'USC','87':'Notre Dame','61':'Georgia','99':'LSU','57':'Florida','213':'Penn State','158':'Nebraska','2633':'Tennessee','2':'Auburn','228':'Clemson','52':'Florida State','2390':'Miami'}
polls=[]
for f in glob.glob('raw/ap_*.json'):
    d=json.load(open(f)); polls.append((d['date'],{r['team']['$ref'].split('/teams/')[1].split('?')[0]:r['current'] for r in d['ranks']},f))
polls.sort()
def rank_at(date,tid):
    p=[x for x in polls if x[0]<date and x[0][:4]==date[:4]]
    if not p: return None,None
    return p[-1][1].get(tid), p[-1][2]
out=[];seen=set()
for f in sorted(glob.glob('raw/sb_*.json')):
    y,w=f[7:-5].split('_')
    for e in json.load(open(f)).get('events',[]):
        if e['id'] in seen: continue
        seen.add(e['id'])
        c=e['competitions'][0]
        if c['status']['type']['name']!='STATUS_FINAL': continue
        cs={x['homeAway']:x for x in c['competitors']}
        for bbside,opside in (('away','home'),('home','away')):
            b=cs[bbside];o=cs[opside]
            if b['team']['id'] not in BB: continue
            neutral=c.get('neutralSite')
            if bbside=='home' and not neutral: continue
            note=(c.get('notes') or [{}])[0].get('headline','') if c.get('notes') else ''
            ccg=bool(neutral and 'Championship' in note)
            if not (c.get('conferenceCompetition') or ccg): continue
            br,pf=rank_at(e['date'],b['team']['id']); orank,_=rank_at(e['date'],o['team']['id'])
            if br is None or orank is not None: continue
            out.append(dict(season=y,week=w,id=e['id'],date=e['date'],bb=b['team']['displayName'],bb_abbr=b['team']['abbreviation'],opp_abbr=o['team']['abbreviation'],bb_side=bbside,bb_id=b['team']['id'],bb_rank=br,opp=o['team']['displayName'],opp_id=o['team']['id'],venue='neutral' if neutral else 'road',bb_score=int(b['score']),opp_score=int(o['score']),poll=pf,note=(c.get('notes') or [{}])[0].get('headline','') if c.get('notes') else ''))
json.dump(out,open('cand.json','w'),indent=1)
print(len(out))
for r in out: print(r['season'],r['week'],r['date'][:10],r['bb_rank'],r['bb'],'@' if r['venue']=='road' else 'vs',r['opp'],r['bb_score'],r['opp_score'],r['note'])
