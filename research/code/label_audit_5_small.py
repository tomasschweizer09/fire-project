# small fires: is the average heat centred on the labelled pixel, even when each one alone is not visible?
import sys,numpy as np,pandas as pd
C=pd.read_parquet(sys.argv[1]+'/cand.parquet',columns=['pid','row','col','label','d_anom','day','cluster_frp','n_viirs'])
k=(C.pid.values.astype('int64')*10000+C.row.values)*10000+C['col'].values; o=np.argsort(k); C=C.iloc[o].reset_index(drop=True); k=k[o]
f=C[C.label==1]; kf=k[f.index]
def look(kk,a,fill):
    i=np.minimum(np.searchsorted(k,kk),len(k)-1); return np.where(k[i]==kk,a[i],fill)
off=[(r,c) for r in range(-2,3) for c in range(-2,3)]
D=np.stack([look(kf+r*10000+c,C.d_anom.values.astype(float),np.nan) for r,c in off],1); L=np.stack([look(kf+r*10000+c,C.label.values,0) for r,c in off],1)
iso=(L.sum(1)==1)&np.isfinite(D).all(1); ring=[i for i,(r,c) in enumerate(off) if max(abs(r),abs(c))==2]
for d in (True,False):
    for a,b in ((0,5),(5,10),(10,50)):
        m=iso&(f.day.values==d)&(f.cluster_frp.values>a)&(f.cluster_frp.values<=b); x=D[m,12]-D[m][:,ring].mean(1)
        print('day' if d else 'night',f'{a}-{b} MW n={m.sum()} centre minus ring {x.mean():.2f} K +- {1.96*x.std()/m.sum()**.5:.2f}; share centre hotter than ring {np.mean(x>0):.2f}')
