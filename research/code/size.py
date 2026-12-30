import sys,pickle,glob; sys.path[:0]=["pipeline","src"]
import pandas as pd,s4_scorecard as C
D={}
for f in sorted(glob.glob(sys.argv[1]+"/pol2/dev*.pkl")):
    p,V=pickle.load(open(f,"rb")); nm={v["name"]:i for i,v in enumerate(V)}
    for n,k in (("live","w02_alone"),("noaa","noaa_strict"),("E13","E13"),("new",nm["N75_0.4"])): D.setdefault(n,[]).append(p["tables"][k]["F"])
for n,v in D.items():
    d=pd.concat(v); b=pd.cut(d["max"],[-1,5,10,50,100,1e9],right=False); g=d.groupby(b,observed=True).found.agg(["size","sum","mean"]).round(3); print(n,len(d),"found",round(d.found.mean(),3),"share of fire power",round(d["sum"][d.found].sum()/d["sum"].sum(),3)); print(g.assign(share_of_fires=(g["size"]/len(d)).round(3)).to_string())
