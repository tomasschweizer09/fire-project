"""Label policies compared by cross-validation, training days only (every 3rd day)."""
import sys,glob; sys.path.insert(0,"pipeline"); import warnings; warnings.filterwarnings("ignore")
import pandas as pd,numpy as np,lightgbm as lgb,time
import s4_3_baseline as B
from s4_6_looks import NOT_INPUTS
F=sorted(glob.glob(r"C:\fires-data\stage4_errors\looks_plus\*.parquet"))[1::3]
D=pd.concat([pd.read_parquet(f) for f in F],ignore_index=True); xs=[c for c in D if c.startswith("x_")]; feats=[c for c in D if c not in NOT_INPUTS and c not in xs]
real=(D.label=="real").values; seen=D.x_before3.values; refuted=(D.x_gap_after_last_min.values<=60)
part,k=B.day_parts(D.date,B.PARTS); p=D.date.map(part).values; p3=p%3
band=pd.cut(D.hour,[-1,5,9,12,14,16,19,23],labels=["0-5","6-9","10-12","13-14","15-16","17-19","20-23"])
noclock=[c for c in feats if c not in("hour","sza")]
one=np.ones(len(D)); bs=real|seen; un=~bs&~refuted
POL={"A today":(real,one,feats),"B seen 3h":(bs,one,feats),"F seen 6h":(real|D.x_before6.values,one,feats),"G B, unproven weigh 0.5":(bs,np.where(un,.5,1),feats),
 "H B, unproven weigh 0.25":(bs,np.where(un,.25,1),feats),"I B without clock":(bs,one,noclock),"J B, no clock, unproven 0.5":(bs,np.where(un,.5,1),noclock)}
truth=real|seen; ev=D["arg"].values; neg=~truth&refuted; print(len(F),"days",len(D),"looks; test real",(truth&ev).sum(),"refuted",(neg&ev).sum(),"unproven",(~truth&~refuted&ev).sum(),flush=True)
sc={}
P={**B.PARAMS,"learning_rate":0.1,"num_threads":4}
for n,(y,use,fs) in POL.items():
    t=time.time(); s=np.zeros(len(D))
    for f in range(3):
        tr=p3!=f; w=use[tr]/D[tr].groupby(["date","event"]).ts.transform("size").values
        s[p3==f]=lgb.train(P,lgb.Dataset(D.loc[tr,feats if fs is feats else fs].astype("float32"),y[tr].astype(int),weight=w),200).predict(D.loc[p3==f,fs].astype("float32"))
    sc[n]=s; q=np.quantile(s[ev&neg],.9)                     # same strictness: 10% of the refuted falses accepted
    a=s>=q; o=[f"{x}: {a[ev&truth&(band==x)].mean():.2f}/{a[ev&neg&(band==x)].mean():.2f}/{a[ev&~truth&~refuted&(band==x)].mean():.2f}" for x in band.cat.categories]
    late=D.hour.between(15,19).values; print("   15-19h, fires a LATER pass confirmed (labels of today):",round(a[ev&real&late].mean(),3),"| NOAA+later pass:",round(a[ev&real&late&(D.h_noaa_now.values>0)].mean(),3)); nf=ev&truth&(D.h_noaa_now.values>0); print(n,f"{time.time()-t:.0f}s | real kept {a[ev&truth].mean():.3f} | unproven accepted {a[ev&~truth&~refuted].mean():.3f} | NOAA-confirmed 15-19h {a[nf&D.hour.between(15,19).values].mean():.2f}, other hours {a[nf&~D.hour.between(15,19).values].mean():.2f}\n   real/refuted/unproven accepted by band:",o,flush=True)
np.savez(r"C:\fires-data\stage4_errors\exp3.npz",**{k[0]:v for k,v in sc.items()})
