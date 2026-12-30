# Read-only audit of the labels. Every 2nd pass of train + validation (locked test days are never read), 3 workers.
import sys, os, time
from concurrent.futures import ProcessPoolExecutor
import numpy as np, pandas as pd
S2='C:/fires-data/stage2/'
cols=['row','col','lat','lon','vza','label','label_near','n_viirs','frp_viirs','cluster','cluster_frp','cand','w','day','t7','t7_anom','d_anom','d','fdc_fire','fdc_cloud','t14_anom']
def one(a):
    i,pid,sp,g=a
    d=pd.read_parquet(S2+f'tables/{pid}.parquet',columns=cols)
    d['split']=sp; d['goes']=g; d['pid']=i
    c=d[d.cand]; n=d[~d.cand]
    k=['t7_anom','d_anom','day','fdc_cloud','pid']
    n=n.sample(1500,weights=n.w,replace=True,random_state=0)[k] if len(n) else n[k]
    return c,n
if __name__=='__main__':
    t0=time.time()
    P=pd.read_csv('results/dataset_v2/passes_selected.csv')
    P=P[P.split.isin(['train','val'])].sort_values('t_med').reset_index(drop=True)
    P=P[[os.path.exists(S2+f'tables/{p}.parquet') for p in P.pass_id]].reset_index(drop=True)
    Q=P.iloc[::2]
    with ProcessPoolExecutor(3) as ex:
        r=list(ex.map(one,[(i,p,s,g) for i,p,s,g in zip(Q.index,Q.pass_id,Q.split,Q.goes)],chunksize=15))
    C=pd.concat([x[0] for x in r],ignore_index=True); N=pd.concat([x[1] for x in r],ignore_index=True)
    C.to_parquet(sys.argv[1]+'/cand.parquet'); N.to_parquet(sys.argv[1]+'/neg.parquet')
    P[['pass_id','split','goes','t_med']].to_parquet(sys.argv[1]+'/pid.parquet')
    print(len(Q),'passes',len(C),'cand rows',int(C.label.sum()),'fire px',round(time.time()-t0),'s')
