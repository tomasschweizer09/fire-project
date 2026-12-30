import glob,numpy as np,pandas as pd
from sklearn.metrics import roc_auc_score as A
lg=lambda p:np.log(np.clip(p,1e-6,1-1e-6)/(1-np.clip(p,1e-6,1-1e-6)))
f=lambda n:sorted(glob.glob(rf"C:\fires-data\**\{n}_dev.parquet",recursive=True))[0]
k=["date","start","row0","col0"]
L=[]
for v in("R03","R04"):
    d=pd.read_parquet(rf"C:\fires-data\kaggle\runs\fires-followup-{v.lower()}\out\followup\{v}_dev.parquet"); d=d[(d.set=="dev")&(d.kind=="new")]
    d=d[d.ts==d.groupby(k).ts.transform("min")].drop_duplicates(k); d[v]=lg(d.score); L.append(d[k+["label","arg","W02",v]] if v=="R03" else d[k+[v]])
D=L[0].merge(L[1],on=k)
for v in("R01","R02"):
    d=pd.read_parquet(f(v)).drop_duplicates(k); d[v]=lg(d.score); D=D.merge(d[k+[v]].assign(date=lambda x:x.date.astype(D.date.dtype)),on=k)
D=D[D["arg"]&D.label.isin(["real","false"])]; y=(D.label=="real").values.astype(int); h=((D.start//3600)-3)%24
z=lambda s:(s-s.mean())/s.std()
S={"W02":D.W02,"R01":D.R01,"R02 (deep)":D.R02,"R03":D.R03,"R04":D.R04,"R03+R04":z(D.R03)+z(D.R04),"R01+R03+R04 (trees)":z(D.R01)+z(D.R03)+z(D.R04),"R02+R04":z(D.R02)+z(D.R04),"R02+R03+R04":z(D.R02)*1.5+z(D.R03)+z(D.R04),"all":z(D.R01)+2*z(D.R02)+z(D.R03)+z(D.R04)}
print(len(D),y.mean())
m=h.between(15,19).values
for n,s in S.items():
    s=s.values; o=[n.ljust(22)]
    for w in(np.ones(len(D),bool),~m,m):
        q=np.quantile(s[w&(y==1)],[.1,.3,.5]); o.append("AUC %.3f removed keeping 90/70/50: %s"%(A(y[w],s[w]),[round(float((s[w&(y==0)]<t).mean()),3) for t in q]))
    print(" | ".join(o))
