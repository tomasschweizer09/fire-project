"""Does the reviewer still improve with more days? Training days only, first look and later looks, LightGBM."""
import sys,glob,warnings,time;warnings.filterwarnings("ignore");sys.path.insert(0,"pipeline")
import numpy as np,pandas as pd,pyarrow.parquet as pq,lightgbm as lgb
from sklearn.metrics import roc_auc_score
from s4_6_looks import NOT_INPUTS
F=sorted(glob.glob(r"C:\fires-data\stage4_errors\looks_plus\*.parquet")); t0=time.time()
L=[]
for f in F:
    d=pd.read_parquet(f); d=d[d.ts==d.groupby("event").ts.transform("min")]
    c=[x for x in d if x not in NOT_INPUTS and not x.startswith("x_")]; d[c]=d[c].astype("float32"); L.append(d)
D=pd.concat(L,ignore_index=True); feats=c; y=((D.label=="real")|D.x_before3).values.astype(int)
u=np.array(sorted(D.date.unique())); test=u[2::4]; rest=[x for x in u if x not in set(test)]
near={str(x) for t in pd.to_datetime(test) for x in [ (t+pd.Timedelta(days=k)).date() for k in(-2,-1,1,2)]}; rest=[x for x in rest if str(x)[:10] not in near]
te=D.date.isin(test).values; ar=te&D["arg"].values; rng=np.random.default_rng(0)
print(len(u),"days;",len(rest),"to train;",te.sum(),"test alerts",flush=True)
P=dict(objective="binary",learning_rate=.05,num_leaves=31,min_child_samples=100,feature_fraction=.8,bagging_fraction=.8,bagging_freq=1,lambda_l2=1.,verbose=-1,num_threads=2,seed=0)
for n in(10,20,40,len(rest)):
    o=[]
    for rep in range(2 if n<len(rest) else 1):
        tr=D.date.isin(rng.choice(rest,n,replace=False)).values
        m=lgb.train(P,lgb.Dataset(D.loc[tr,feats],y[tr]),{10:120,20:180,40:250}.get(n,350)); p=m.predict(D.loc[ar,feats]); Y=y[ar]
        q=np.quantile(p[Y==1],.1); o.append((roc_auc_score(Y,p),(p[Y==0]<q).mean()))
    print(n,"days: AUC %.3f, false removed keeping 90%% of real %.3f"%tuple(np.mean(o,0)),round(time.time()-t0),"s",flush=True)
