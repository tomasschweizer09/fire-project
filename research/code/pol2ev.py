import sys,pickle,glob,os
sys.path[:0]=["pipeline","src",r"C:\fires-data\stage4_errors\policy"]
import numpy as np,pandas as pd,s4_scorecard as C
pd.set_option("display.width",250); pd.set_option("display.max_columns",60)
HERE=os.path.dirname(os.path.abspath(__file__)); parts=[]
for f in sorted(glob.glob(HERE+r"\pol2\dev*.pkl")): p,V=pickle.load(open(f,"rb")); parts.append(p)
D=pd.concat([p["D"] for p in parts],ignore_index=True); D["date"]=D.date.astype(str); Q,H,S=C.Q,C.H,C.S
nr=C.join(parts,"noaa_strict"); nq=Q.count(nr,D,"fdc_fire",S.NOAA_STRICT,C.RULE,False)
ref=C.shares(C.join(parts,"E13")["got"]); hours=[h for h,x in ref.items() if x["noaa_real"]>=H.MIN_NOAA]
season=set(D[D.scored&(D.season=="fire")].date); blocks=sorted(D.block.unique()); d2b=dict(zip(D.date,D.block))
sd=D[D.date.isin(season)].groupby("block").size().reindex(blocks,fill_value=0).values
live=C.join(parts,"w02_alone")["got"].groupby("hour").got.sum(); rows=[]; per={}; Fh={}
for k,n in [("w02_alone","live"),("detector_alone","detector")]+[(i,v["name"]) for i,v in enumerate(V)]:
    r=C.join(parts,k); q=C.judge(Q.count(r,D,"REV",.5,"first",False),nq,C.shares(r["got"]),ref,hours)
    g=r["got"].groupby("hour").got.sum(); f={h:int(v.split("/")[0]) for h,v in q["H2_found"].items()}
    e=r["E"]; e=e[(e.status!="real")&e.day.astype(str).isin(season)] if "day" in e else e
    h=((e.start//3600)-3)%24; per[n]=e.assign(b=e.day.astype(str).map(d2b)).groupby("b").size().reindex(blocks,fill_value=0).values
    dd=(g-live)[7:22]
    rows.append(dict(name=n,nr=q["not_real_per_day"],false=q["false_per_day"],real=q["real_share"],fires=q["any"],big=round((q[">=100 MW"] or 0)*37),D=bool(q["D1_D5"] and q["D6"]),H2=q["H2"],short=q["H2_hours_short"],noaa16_22=sum(v for a,v in f.items() if a>=16),noaa=sum(f.values()),worse=dict(dd[dd<0]),nr15_19=round(((h>=15)&(h<=19)).sum()/len(season),1)))
    if k!="detector_alone": Fh[n]=r["F"]
print(len(parts),"blocks",hours); T=pd.DataFrame(rows).sort_values("nr"); print(T.to_string(index=False)); T.to_csv(HERE+r"\pol2\table.csv",index=False)
print("F columns",Fh["live"].columns.tolist()); print(Fh["live"].head(2).to_string())
rng=np.random.default_rng(0)
for n in per:
    if n in("live","detector"): continue
    x=[]
    for _ in range(3000):
        i=rng.integers(0,len(blocks),len(blocks))
        if sd[i].sum() and per["live"][i].sum(): x.append((per[n][i].sum()/per["live"][i].sum()-1,per[n][i].sum()/per["CAND"][i].sum()-1))
    x=np.array(x); print(n.ljust(12),"vs live",np.percentile(x[:,0],[50,2.5,97.5]).round(2),"vs candidate",np.percentile(x[:,1],[50,2.5,97.5]).round(2))
pickle.dump(Fh,open(HERE+r"\pol2\F.tmp","wb"))
