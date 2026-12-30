import sys,pandas as pd,numpy as np
E=pd.read_parquet(sys.argv[1]); E["B"]=pd.cut(E.h,[-1,6,14,16,19,23],labels=["0-6","7-14","15-16","17-19","20-23"])
q=E.assign(r=E.status=="real").groupby(["src","B"],observed=True).r.agg(["size","sum","mean"]).round(2); print(q.unstack(0).to_string())
n=E[E.src=="noaa"].assign(r=lambda x:x.status=="real").groupby("B",observed=True).r.mean()
print("If NOAA's strict alerts were all as true at every hour as at 7-14 h: extra real ones hidden by the ruler")
for s in("live","cand","avg"):
    x=E[E.src==s].assign(r=lambda y:y.status=="real").groupby("B",observed=True).r.agg(["size","sum"]); k=(n["7-14"]/n).clip(lower=1); a=np.minimum(x["sum"]*k,x["size"]); print(s,"not real/30 days",int((x["size"]-x["sum"]).sum()),"->",int((x["size"]-a).sum()))
print(E[E.src=="noaa"].assign(r=lambda x:x.status).groupby(["B","r"],observed=True).size().unstack().to_string())
