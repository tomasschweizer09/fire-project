"""Ways of COMBINING the tree and the reviewers already trained, with the unchanged scorecard. Nothing is trained."""
import sys,json,pickle,time,os
sys.path[:0]=["pipeline","src"]
import numpy as np,pandas as pd
import s4_scorecard as C
S=C.S; H=C.H; alerts=C.alerts
OUT=r"C:\fires-data\stage4_errors\policy"; HERE=os.path.dirname(os.path.abspath(__file__))
lg=lambda p:np.log(np.clip(p,1e-6,1-1e-6)/(1-np.clip(p,1e-6,1-1e-6)))
P=lambda v:rf"C:\fires-data\kaggle\runs\fires-followup-{v.lower()}\out\followup\{v}_dev.parquet"
R=pd.read_parquet(P("R04")); q=pd.read_parquet(P("R03"),columns=["date","ts","row","col","score"]).rename(columns={"score":"s3"})
n0=len(R); R=R.merge(q,on=["date","ts","row","col"],validate="one_to_one"); assert len(R)==n0
R["date"]=R.date.astype(str); R["R04"]=lg(R.score); R["R03"]=lg(R.s3); R["AVG"]=(R.R03+R.R04)/2
SRC=["R03","R04","AVG"]
T=json.load(open(HERE+r"\thr.json"))
a=R[R["arg"]&(R.set=="dev")]; a=a[(a.ts==a.groupby(["date","start","row0","col0"]).ts.transform("min"))&(a.kind=="new")&(a.label=="real")]
G={(s,k):float(np.quantile(a[s],1-k,method="lower")) for s in SRC for k in(.9,.75,.6,.5,.4,.3)}
V=[]
def add(name,src,thr,later,tree=None): V.append(dict(name=name,src=src,thr=np.broadcast_to(np.asarray(thr,float),24),later=later,tree=tree))
add("BASE_R04_0.3_1","R04",G["R04",.3],1); add("BASE_R04_0.5_0","R04",G["R04",.5],0)
for k in(.9,.75,.6,.5,.4,.3):
  for l in(0,1):
    add(f"AVG_{k}_{l}","AVG",G["AVG",k],l)
    for s in("R04","AVG"):
      add(f"TREE15_{s}_{k}_{l}",s,G[s,k],l,range(15,24))
      for how in("real","noaa"): add(f"HOUR_{s}_{how}_{k}_{l}",s,T[f"{s}_{how}"][str(k)],l)
class Day(C.Day):
    def __init__(self,df,det,date,a0,shape,R,warm=False):
        super().__init__(df,det,date,a0,shape,R,warm)
        px=self.px; qq=px[["ts","row","col","i"]].astype("int64").merge(R[R.date==date][["ts","row","col"]+SRC],on=["ts","row","col"]).sort_values(["i","ts"])
        self.asked={i:(g.ts.values,{s:g[s].values for s in SRC}) for i,g in qq.groupby("i")}
        t=alerts.alert_pixels(df[(df.scan.values.astype("datetime64[s]").astype("int64")>=a0-3600)],det,C.TREE["threshold_raw"],shape,C.TREE["rule"])
        m=px[["ts","row","col","i"]].merge(t[["ts","row","col"]],on=["ts","row","col"])
        self.treeyes={i:np.unique(g.ts.values) for i,g in m.groupby("i")}
    def decide(self,v,sent_before):
        ok=np.full(len(self.start),C.NEVER)
        before={i for i,t,x,c in zip(self.px.i,self.px.ts,self.px.row,self.px["col"]) if t<self.a0 and (t,x,c) in sent_before}
        for i in range(len(ok)):
            if i in before: ok[i]=self.start[i]; continue
            if i in self.asked:
                t,p=self.asked[i]; h=((t//3600)-3)%24
                add=np.full(len(t),float(v["later"])); add[0]=0
                yes=p[v["src"]]>=v["thr"][h]+add
                if yes.any(): ok[i]=t[np.argmax(yes)] if np.argmax(yes) else self.start[i]
            if v["tree"] is not None and i in self.treeyes:
                t=self.treeyes[i]; t=t[np.isin(((t//3600)-3)%24,list(v["tree"]))]
                if len(t): ok[i]=min(ok[i],t[0])
            near=min((ok[j] for j in self.links.get(i,[])),default=C.NEVER)
            if near<C.NEVER: ok[i]=min(ok[i],max(near,self.start[i]))
        return ok
C.Day=Day
if __name__=="__main__":
    days=pd.read_csv(C.RESULTS/"stage3"/"days.csv")
    for b in sys.argv[1].split(","):
        f=rf"{OUT}\{b}.pkl"
        if os.path.exists(f): continue
        for v in V: v.update(id=v["name"],warmup="own")
        r=C.one_block((b,"W02","dev_v3c",R[R.date.isin(days[days.block==b].date)],V,set()))
        pickle.dump((r[1],[{**v,"tree":None if v["tree"] is None else list(v["tree"])} for v in V]),open(f+".tmp","wb")); os.replace(f+".tmp",f)
        print(b,r[1]["info"],r[1]["seconds"],flush=True)
