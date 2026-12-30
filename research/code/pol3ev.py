import sys,pickle,glob,os
sys.path[:0]=["pipeline","src",r"C:\fires-data\stage4_errors\policy"]
import numpy as np,pandas as pd,s4_scorecard as C
from fires.alerts import km
pd.set_option("display.width",250); pd.set_option("display.max_columns",60)
HERE=os.path.dirname(os.path.abspath(__file__)); T={}; Ds=[]
for f in sorted(glob.glob(HERE+r"\pol3\dev*.pkl")):
    for d in("pol2","pol3"):
        p,V=pickle.load(open(f.replace("pol3",d),"rb")); nm={v["name"]:i for i,v in enumerate(V)}
        if d=="pol2": nm.update(live="w02_alone",detector="detector_alone",noaa="noaa_strict",E13="E13"); Ds.append(p["D"])
        for n,k in nm.items():
            if n=="CAND" or not n.startswith("T"): T.setdefault((n),[]).append(p["tables"][k])
D=pd.concat(Ds,ignore_index=True); D["date"]=D.date.astype(str); Q,H,S=C.Q,C.H,C.S
J=lambda n:{x:pd.concat([q[x] for q in T[n]],ignore_index=True) for x in("E","F","pix","S","got")}
nr=J("noaa"); nq=Q.count(nr,D,"fdc_fire",S.NOAA_STRICT,C.RULE,False); ref=C.shares(J("E13")["got"]); hours=[h for h,x in ref.items() if x["noaa_real"]>=H.MIN_NOAA]
R=J("detector")["E"]; R=R[R.status=="real"].reset_index(drop=True); R["h"]=((R.start//3600)-3)%24
def near(e,a=3600):
    s=e.start.values; la=e.lat.values; lo=e.lon.values; o=[]
    for r in R.itertuples():
        g=(s>=r.start-86400)&(s<=r.start+a); o.append(g.any() and km(r.lat,r.lon,la[g],lo[g]).min()<=7)
    return np.array(o)
un=~near(nr["E"],6*3600); aft=un&R.h.isin([15,16]).values
live=J("live")["got"].groupby("hour").got.sum(); season=set(D[D.scored&(D.season=="fire")].date); rows=[]
for n in T:
    if n in("noaa","E13") or n.startswith("N_"): continue
    r=J(n); q=C.judge(Q.count(r,D,"REV",.5,"first",False),nq,C.shares(r["got"]),ref,hours); g=r["got"].groupby("hour").got.sum(); dd=(g-live)[7:22]; w=near(r["E"])
    rows.append(dict(name=n,nr=q["not_real_per_day"],real=round(q["real_share"],3),fires=round(q["any"],3),big=round((q[">=100 MW"] or 0)*37),D=bool(q["D1_D5"] and q["D6"]),short=q["H2_hours_short"],worse=dict(dd[dd<0]),real_n=int((r["E"].status=="real").sum()),unseen_all=int((w&un).sum()),unseen_15_16=int((w&aft).sum())))
print(len(Ds),"blocks; real spots NOAA doesn't see",un.sum(),"at 15-16h",aft.sum()); print(pd.DataFrame(rows).sort_values("nr").to_string(index=False))
x=pd.DataFrame(rows).sort_values("nr").rename(columns=dict(name="setting",nr="not_real_per_day",real="real_share",fires="fires_found",big="big_of_37",D="D1_D6",short="H2_hours_short",worse="noaa_fires_vs_live_7_22h",real_n="real_alerts",unseen_all="real_spots_noaa_misses_all_hours_of_1217",unseen_15_16="same_15_16h_of_193")); x.to_csv(sys.argv[1],index=False)
