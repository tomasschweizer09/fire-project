import sys,glob,json,warnings;warnings.filterwarnings("ignore")
sys.path.insert(0,'pipeline')
import numpy as np,pandas as pd
F=sorted(glob.glob(r"C:\fires-data\stage4_errors\looks_plus\*.parquet"))[1::3]
D=pd.concat([pd.read_parquet(f,columns=["date","event","ts","label","hour","arg","kind","h_noaa_now","x_before3","x_gap_after_last_min","W02"]) for f in F],ignore_index=True)
z=np.load(r"C:\fires-data\stage4_errors\exp3.npz"); print(list(z),len(D))
lg=lambda p:np.log(np.clip(p,1e-6,1-1e-6)/(1-np.clip(p,1e-6,1-1e-6)))
S={"R03":lg(z["A"]),"R04":lg(z["G"])}; S["AVG"]=(S["R03"]+S["R04"])/2
first=(D.ts==D.groupby(["date","event"]).ts.transform("min")).values
truth=(D.label=="real").values|D.x_before3.values
h=D.hour.astype(int).values
K=[.97,.95,.93,.9,.87,.84,.8,.75,.7,.6,.5,.4,.3]
out={}
for n,s in S.items():
  for how,m in (("real",truth&first&(D.kind=="new").values),("noaa",truth&(D.h_noaa_now.values>0))):
    T={}
    for k in K:
      g=np.quantile(s[m],1-k); v=[]
      for x in range(24):
        w=m&(np.minimum((h-x)%24,(x-h)%24)<=1)        # this hour and its neighbours
        nx=w.sum(); q=np.quantile(s[w],1-k) if nx else g
        v.append(float((nx*q+50*g)/(nx+50)))           # few examples: pulled to the global threshold
      T[k]=v
    out[f"{n}_{how}"]=T
    print(n,how,m.sum(),"global .5",round(float(np.quantile(s[m],.5)),2),"by hour .5",[round(x,1) for x in T[.5]])
json.dump(out,open(sys.argv[1],"w"))
for v in("R03","R04"):
  t=json.load(open(f"C:/fires-data/kaggle/runs/fires-scorecard-{v.lower()}/out/scorecard/{v}_scorecard.json"))["all"]; print(v,{r["keep"]:round(float(lg(np.array(r["t0"]))),2) for r in t if r["keep"] and r.get("later")==0})
