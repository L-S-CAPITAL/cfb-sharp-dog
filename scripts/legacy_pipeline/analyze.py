import json,glob,datetime as dt,csv,math,re
c=json.load(open('cand.json'))
# ---- ESPN odds
PREF={'2021':['consensus','Caesars Sportsbook','Caesars Sportsbook (New Jersey)','DraftKings'],'2022':['consensus','ESPN BET','Caesars Sportsbook','DraftKings'],'2023':['consensus','DraftKings','Caesars Sportsbook (New Jersey)','ESPN BET'],'2024':['ESPN BET'],'2025':['ESPN BET','Draft Kings'],'2026':['Draft Kings']}
def num(x):
    try: return float(str(x).replace('+',''))
    except: return None
def espn_line(r):
    d=json.load(open(f"raw/odds_{r['id']}.json"))
    items={i['provider']['name']:i for i in d['items']}
    for p in PREF[r['season']]+list(items):
        i=items.get(p)
        if not i or 'Live' in p or p in ('accuscore','numberfire','teamrankings'): continue
        bs=i['awayTeamOdds'] if r['bb_side']=='away' else i['homeTeamOdds']
        os_=i['homeTeamOdds'] if r['bb_side']=='away' else i['awayTeamOdds']
        line=None;kind='current'
        cl=bs.get('close',{}).get('pointSpread',{}).get('american')
        if cl is not None and num(cl) is not None and abs(num(cl))<=60 and str(cl)[0] in '-+0123456789' and not (abs(num(cl))>=100): line=num(cl);kind='close'
        else:
            det=(i.get('details') or '').strip()
            if det.upper() in ('EVEN','PK','PICK'): line=0.0
            else:
                m=re.match(r'(\S+)\s+(-?[\d.]+)$',det)
                if m:
                    v=float(m.group(2)); line = v if m.group(1)==r['bb_abbr'] else -v
        if line is None: continue
        ml_o=num(os_.get('close',{}).get('moneyLine',{}).get('american')) if os_.get('close') else None
        if ml_o is None: ml_o=os_.get('moneyLine')
        ml_b=num(bs.get('close',{}).get('moneyLine',{}).get('american')) if bs.get('close') else None
        if ml_b is None: ml_b=bs.get('moneyLine')
        return line,ml_o,ml_b,f"ESPN/{p} ({kind})"
    return None,None,None,None
# ---- Action Network
an=[]
for f in glob.glob('raw/anw_*.json'):
    for g in json.load(open(f)).get('games',[]): an.append(g)
def norm(s): return re.sub(r'[^a-z]','',s.lower().replace('miami (fl)','miami').replace('state','st'))
def an_match(r):
    t=dt.datetime.fromisoformat(r['date'].replace('Z','+00:00'))
    best=None
    for g in an:
        gt=dt.datetime.fromisoformat(g['start_time'].replace('Z','+00:00'))
        if abs((gt-t).total_seconds())>36*3600: continue
        names={tm['id']:norm(tm['full_name']) for tm in g['teams']}
        bbid=[k for k,v in names.items() if v==norm(r['bb'])]
        opid=[k for k,v in names.items() if v==norm(r['opp'])]
        if bbid and opid: return g,bbid[0],opid[0]
    return None,None,None
rows=[]
for r in c:
    line,mlo,mlb,src=espn_line(r)
    g,bbid,opid=an_match(r)
    tix=ml_tix=an_line=None
    if g:
        ev=g.get('markets',{}).get('15',{}).get('event',{})
        for o in ev.get('spread',[]):
            if o['team_id']==bbid:
                an_line=o['value']; p=o.get('bet_info',{}).get('tickets',{}).get('percent')
                tix=p if p else None
        for o in ev.get('moneyline',[]):
            if o['team_id']==bbid:
                p=o.get('bet_info',{}).get('tickets',{}).get('percent'); ml_tix=p if p else None
    if line is None and an_line is not None: line=an_line; src='ActionNetwork consensus (book 15)'
    r.update(bb_line=line,dog_ml=mlo,bb_ml=mlb,line_src=src,an_line=an_line,an_matched=bool(g),bb_spread_tix=tix,bb_ml_tix=ml_tix)
    rows.append(r)
json.dump(rows,open('rows.json','w'),indent=1)
print('no line:',[ (r['season'],r['bb'],r['opp']) for r in rows if r['bb_line'] is None])
print('no AN match:',[ (r['season'],r['bb'],r['opp']) for r in rows if not r['an_matched']])
diff=[(r['season'],r['bb'],r['opp'],r['bb_line'],r['an_line']) for r in rows if r['an_line'] is not None and r['bb_line'] is not None and abs(r['an_line']-r['bb_line'])>=2]
print('line diffs >=2:',diff)
