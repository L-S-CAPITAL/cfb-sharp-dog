import json,csv,math
from collections import defaultdict
rows=json.load(open('rows.json'))
CORE={'Alabama Crimson Tide','Ohio State Buckeyes','Michigan Wolverines','Texas Longhorns','Oklahoma Sooners','USC Trojans','Notre Dame Fighting Irish','Georgia Bulldogs'}
out=[]
for r in rows:
    L=r['bb_line']
    if L is None or L>=0: continue  # blue-blood must be the favorite
    dog_line=-L
    m=r['opp_score']-r['bb_score']
    a=m+dog_line
    ats='W' if a>0 else ('L' if a<0 else 'P')
    su='W' if m>0 else 'L'
    ml=r['dog_ml']
    ml_pnl=None
    if ml is not None:
        ml_pnl=(ml/100 if ml>0 else 100/abs(ml)) if su=='W' else -1.0
    r2=dict(season=r['season'],week=r['week'],date_utc=r['date'][:10],venue=r['venue'],game_note=r['note'],blue_blood=r['bb'],bb_ap_rank=r['bb_rank'],core_set=r['bb'] in CORE,underdog=r['opp'],bb_spread=L,dog_spread=dog_line,line_source=r['line_src'],an_consensus_bb_spread=r['an_line'],bb_score=r['bb_score'],dog_score=r['opp_score'],dog_margin=m,dog_ats=ats,dog_su=su,dog_ml_close=ml,bb_ml_close=r['bb_ml'],ats_pnl_110=(0.9091 if ats=='W' else (-1 if ats=='L' else 0)),ml_pnl=ml_pnl,bb_spread_ticket_pct=r['bb_spread_tix'],bb_ml_ticket_pct=r['bb_ml_tix'],ticket_source='Action Network consensus (book 15) public %' if r['bb_spread_tix'] else '',espn_event_id=r['id'])
    out.append(r2)
out.sort(key=lambda x:x['date_utc'])
with open('blue_blood_fade_backtest.csv','w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=list(out[0]));w.writeheader();w.writerows(out)
def binom_p(k,n,p):  # P(X>=k)
    return sum(math.comb(n,i)*p**i*(1-p)**(n-i) for i in range(k,n+1))
def summ(g,label):
    W=sum(x['dog_ats']=='W' for x in g);L=sum(x['dog_ats']=='L' for x in g);P=sum(x['dog_ats']=='P' for x in g);n=len(g)
    if n==0: print(f"{label:38s} n=0");return
    roi=sum(x['ats_pnl_110'] for x in g)/n*100
    su=sum(x['dog_su']=='W' for x in g)
    mlg=[x for x in g if x['ml_pnl'] is not None]; mlroi=sum(x['ml_pnl'] for x in mlg)/len(mlg)*100 if mlg else float('nan')
    cov=W/(W+L)*100 if W+L else float('nan')
    pv=binom_p(W,W+L,0.5238) if W+L else float('nan')
    avg=sum(x['dog_spread'] for x in g)/n
    print(f"{label:38s} n={n:3d} ATS {W}-{L}-{P} cover {cov:5.1f}% ROI {roi:+6.1f}% | SU upsets {su} ({su/n*100:.0f}%) ML ROI {mlroi:+6.1f}% (n={len(mlg)}) | avg dog +{avg:.1f} | p(>=W|52.38%)={pv:.3f}")
def block(g,t):
    print('\n==',t)
    for y in sorted(set(x['season'] for x in g)): summ([x for x in g if x['season']==y],f"  {y}")
    summ([x for x in g if x['season']!='2021'],"  2022-2026 TOTAL")
    summ(g,"  2021-2026 TOTAL")
    summ([x for x in g if x['venue']=='road' and x['season']!='2021'],"  2022-26 true road only")
    summ([x for x in g if x['venue']=='neutral' and x['season']!='2021'],"  2022-26 neutral only")
block(out,'BASE: full blue-blood list, road+neutral, ranked fav vs unranked conf dog')
block([x for x in out if x['core_set']],'CORE 8 set')
sp=[x for x in out if x['season'] in ('2024','2025','2026')]
print('\n== PUBLIC FILTER (2024-2026 only, Action Network spread tickets on blue-blood)')
print('  games in window:',len(sp),' with spread ticket %:',sum(x['bb_spread_ticket_pct'] is not None for x in sp))
summ(sp,'  2024-26 all (no filter)')
for th in (60,70,75,80):
    summ([x for x in sp if (x['bb_spread_ticket_pct'] or 0)>th],f"  spread tix >{th}%")
summ([x for x in sp if x['bb_spread_ticket_pct'] is not None and x['bb_spread_ticket_pct']<=75],"  spread tix <=75%")
summ([x for x in sp if (x['bb_spread_ticket_pct'] or 0)>75 and x['venue']=='road'],"  spread tix >75% road only")
summ([x for x in sp if (x['bb_spread_ticket_pct'] or 0)>75 and x['core_set']],"  spread tix >75% core8")
summ([x for x in sp if (x['bb_ml_ticket_pct'] or 0)>75],"  ML tix >75%")
import statistics
t=[x['bb_spread_ticket_pct'] for x in sp if x['bb_spread_ticket_pct'] is not None]
print('  median bb spread ticket %:',statistics.median(t),' share >75%:',sum(v>75 for v in t),'/',len(t))
print('excluded (bb not favored):',[(r['season'],r['bb'],r['opp'],r['bb_line']) for r in rows if r['bb_line'] is not None and r['bb_line']>=0])
