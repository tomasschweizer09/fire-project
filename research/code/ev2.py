import sys,pickle,glob;sys.path[:0]=["pipeline","src",sys.argv[1]]
import numpy as np,pandas as pd,s4_scorecard as C
parts=[];Q,H,S=C.Q,C.H,C.S
for f in sorted(glob.glob(r"C:\fires-data\stage4_errors\policy\dev*.pkl")): p,V=pickle.load(open(f,"rb")); parts.append(p)
D=pd.concat([p["D"] for p in parts],ignore_index=True); D["date"]=D.date.astype(str); print(D.columns.tolist())
nm={v["name"]:i for i,v in enumerate(V)}; nm.update({"live":"w02_alone","detector":"detector_alone"})
season=set(D[D.scored&(D.season=="fire")].date); print(len(season)); E={};g={}
for n,k in nm.items():
    r=C.join(parts,k); e=r["E"]; E[n]=e[(e.status!="real")]; g[n]=r["got"]
dcol="day" if "day" in E["live"] else "date"; print(E["live"].columns.tolist())
cnt=lambda e:e[e[dcol].astype(str).isin(season)]
hr=lambda e:((e.start//3600)-3)%24
sel=["live","detector","AVG_0.4_0","AVG_0.5_0","TREE15_AVG_0.3_0","TREE15_AVG_0.4_0","TREE15_AVG_0.5_1","BASE_R04_0.3_1"]
print("not real a day by start hour band 0-6,7-14,15-19,20-23, and 17-18")
for n in sel:
    e=cnt(E[n]); h=hr(e); b=[((h>=a)&(h<=z)).sum()/len(season) for a,z in((0,6),(7,14),(15,19),(20,23),(17,18))]; print(n,round(len(e)/len(season),1),[round(x,1) for x in b])
live=g["live"].groupby("hour").got.sum(); need=C.shares(C.join(parts,"E13")["got"])
print("never worse than live, hour by hour (H2 hours) / allowing one fire less:")
rows=[]
for n in nm:
    c=g[n].groupby("hour").got.sum(); d=(c-live)[7:22]; rows.append((round(len(cnt(E[n]))/len(season),2),n,int((d<0).sum()),int((d<-1).sum()),dict(d[d<0]),int(c.sum())))
for r in sorted(rows):
    if r[3]<=1 and r[0]<75: print(r)
print({h:(int(g["TREE15_AVG_0.4_0"].groupby("hour").got.sum()[h]),int(live[h]),need[h]["noaa_real"]) for h in range(7,23)})
rng=np.random.default_rng(0); blocks=sorted(D.block.unique())
def per(n): e=cnt(E[n]).assign(b=lambda x:x[dcol].astype(str).map(dict(zip(D.date,D.block)))); return e.groupby("b").size().reindex(blocks,fill_value=0).values
sd=D[D.date.isin(season)].groupby("block").size().reindex(blocks,fill_value=0).values
for n in("TREE15_AVG_0.4_0","TREE15_AVG_0.3_0","AVG_0.4_0","BASE_R04_0.3_1"):
    a,b=per(n),per("live"); x=[]
    for _ in range(4000):
        i=rng.integers(0,len(blocks),len(blocks)); 
        if sd[i].sum(): x.append((a[i].sum()/sd[i].sum(),(a[i].sum()/b[i].sum()-1)))
    x=np.array(x); print(n,"a day 95%",np.percentile(x[:,0],[2.5,97.5]).round(1),"change vs live",round(a.sum()/b.sum()-1,2),np.percentile(x[:,1],[2.5,97.5]).round(2))
