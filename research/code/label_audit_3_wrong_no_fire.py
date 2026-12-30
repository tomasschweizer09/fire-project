# pixels taught as 'no fire' where NOAA strict says fire: does another pass see fire there within 12 h?
import sys,numpy as np,pandas as pd
from scipy.spatial import cKDTree
sp=sys.argv[1]; S2='C:/fires-data/stage2/'
C=pd.read_parquet(sp+'/cand.parquet',columns=['pid','row','col','lat','lon','label','label_near','day','fdc_fire','split','d_anom'])
A=C[C.fdc_fire==4].copy(); P=pd.read_parquet(sp+'/pid.parquet'); A['t']=pd.to_datetime(P.t_med).loc[A.pid].values
lab=C[C.label==1]
A['near2']=False
xyz=lambda la,lo:np.c_[np.cos(np.radians(la))*np.cos(np.radians(lo)),np.cos(np.radians(la))*np.sin(np.radians(lo)),np.sin(np.radians(la))]*6371
print('NOAA strict px',len(A),'touching a label',round((A.label_near==1).mean(),3))
Z=A[A.label_near==0]
V=pd.concat([pd.read_parquet(S2+'viirs_points.parquet',columns=['lat','lon','t']),pd.read_parquet(S2+'modis_points.parquet',columns=['lat','lon','t'])],ignore_index=True)
V=V.sort_values('t',ignore_index=True); vt=V.t.values.astype('datetime64[s]').astype('int64'); la,lo=V.lat.values,V.lon.values
def conf(Z,shift=0):
    hit=np.zeros((len(Z),2),bool); pos={i:n for n,i in enumerate(Z.index)}
    for t,g in Z.groupby('t'):
        t=int(pd.Timestamp(t).timestamp())+shift*86400; q=xyz(g.lat.values,g.lon.values); n=[pos[i] for i in g.index]
        for j,(a,b) in enumerate(((-15*60,15*60),(-12*3600,12*3600))):
            i0,i1=np.searchsorted(vt,[t+a,t+b])
            if i1>i0: hit[n,j]=cKDTree(xyz(la[i0:i1],lo[i0:i1])).query(q,distance_upper_bound=5)[0]<=5
    return hit
h=conf(Z); ch=np.mean([conf(Z,s).mean(0) for s in (-30,30)],0)
print("taught 'no fire' but NOAA strict says fire:",len(Z),'| point <=5 km within 15 min',round(h[:,0].mean(),3),'| within 12 h',round(h[:,1].mean(),3),'| by luck (same place, 30 days away)',ch.round(3))
for d in (True,False): m=Z.day.values==d; print('day' if d else 'night',int(m.sum()),'within 12 h',round(h[m,1].mean(),3))
print('those probably wrong per 1000 fire px:',round(1000*h[:,1].sum()/len(lab),1))
