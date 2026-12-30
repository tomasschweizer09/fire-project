"""Extra ways of combining models that exist, with NOAA's own fire code as a second voice. Unchanged scorecard. Dev days only."""
import sys,os,pickle,json
sys.path.insert(0,r"C:\fires-data\stage4_errors\policy")
import policy as B
from policy import C,alerts,np,pd,R,G
OUT=os.path.join(os.path.dirname(os.path.abspath(__file__)),"pol2")
V=[]
AFT=list(range(15,24)); ALL=list(range(24))
def add(name,k,noaa=None,nk=None,tree=None,tthr=2.0): V.append(dict(name=name,id=name,warmup="own",k=k,t0=G["AVG",k],noaa=noaa,nmin=-99. if nk is None else G["AVG",nk],tree=tree,tthr=tthr))
add("CAND",.4,tree=AFT)                                   # must equal TREE15_AVG_0.4_0
for k in(.3,.4,.5):
    add(f"N_{k}",k,noaa=ALL)                               # reviewer yes OR NOAA's fire code there
    add(f"N75_{k}",k,noaa=ALL,nk=.9)                       # the same, but the reviewer must not find it hopeless
    add(f"N_{k}_T35",k,noaa=ALL,tree=AFT,tthr=3.5)
add("T3_0.4",.4,tree=AFT,tthr=3.0); add("T4_0.4",.4,tree=AFT,tthr=4.0)
class Day(B.Day):
    def __init__(s,df,det,date,a0,shape,R_,warm=False):
        super().__init__(df,det,date,a0,shape,R_,warm)
        ts=df.scan.values.astype("datetime64[s]").astype("int64"); d=df[(ts>=a0-3600)&(ts<a0+C.S.H24)]
        n=d[d.fdc_fire>C.S.NOAA_STRICT]; nts=n.scan.values.astype("datetime64[s]").astype("int64")
        # NOAA pixel on, or next to, one of the spot's own pixels in the same image
        N=pd.concat([pd.DataFrame({"ts":nts,"row":n.row.values+i,"col":n["col"].values+j}) for i in(-1,0,1) for j in(-1,0,1)]).drop_duplicates()
        m=s.px[["ts","row","col","i"]].merge(N,on=["ts","row","col"]); s.nyes={i:np.unique(g.ts.values) for i,g in m.groupby("i")}
        s.tyes={}
        for q in(2.0,3.0,3.5,4.0):
            t=alerts.alert_pixels(d,det,q,shape,"2of3"); m=s.px[["ts","row","col","i"]].merge(t[["ts","row","col"]],on=["ts","row","col"])
            s.tyes[q]={i:np.unique(g.ts.values) for i,g in m.groupby("i")}
    def decide(s,v,sent):
        ok=np.full(len(s.start),C.NEVER); hr=lambda t:((t//3600)-3)%24
        before={i for i,t,x,c in zip(s.px.i,s.px.ts,s.px.row,s.px["col"]) if t<s.a0 and (t,x,c) in sent}
        for i in range(len(ok)):
            if i in before: ok[i]=s.start[i]; continue
            if i in s.asked:
                t,p=s.asked[i]; p=p["AVG"]; y=p>=v["t0"]
                if y.any(): ok[i]=t[np.argmax(y)] if np.argmax(y) else s.start[i]
                if v["noaa"] and i in s.nyes:
                    y=np.isin(t,s.nyes[i])&np.isin(hr(t),v["noaa"])&(p>=v["nmin"])
                    if y.any(): ok[i]=min(ok[i],t[np.argmax(y)])
            if v["tree"] and i in s.tyes[v["tthr"]]:
                t=s.tyes[v["tthr"]][i]; t=t[np.isin(hr(t),v["tree"])]
                if len(t): ok[i]=min(ok[i],t[0])
            near=min((ok[j] for j in s.links.get(i,[])),default=C.NEVER)
            if near<C.NEVER: ok[i]=min(ok[i],max(near,s.start[i]))
        return ok
C.Day=Day
if __name__=="__main__":
    days=pd.read_csv(C.RESULTS/"stage3"/"days.csv")
    for b in sys.argv[1].split(","):
        f=rf"{OUT}\{b}.pkl"
        if os.path.exists(f): continue
        r=C.one_block((b,"W02","dev_v3c",R[R.date.isin(days[days.block==b].date)],V,set()))
        pickle.dump((r[1],V),open(f+".tmp","wb")); os.replace(f+".tmp",f); print(b,r[1]["seconds"],flush=True)
