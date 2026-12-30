import sys,numpy as np,pandas as pd
sys.path.insert(0,'src'); sp=sys.argv[1]
C=pd.read_parquet(sp+'/cand.parquet'); N=pd.read_parquet(sp+'/neg.parquet')
key=lambda p,r,c:(p.astype('int64')*10000+r)*10000+c
k=key(C.pid.values,C.row.values.astype('int64'),C['col'].values.astype('int64'))
o=np.argsort(k); C=C.iloc[o].reset_index(drop=True); k=k[o]
def look(kk,arr,fill=np.nan):
    i=np.searchsorted(k,kk); i=np.minimum(i,len(k)-1); hit=k[i]==kk
    return np.where(hit,arr[i],fill)
da=C.d_anom.values.astype('float64'); lab=C.label.values.astype('float64')
q={d:N[N.day==d].d_anom.quantile([.5,.95,.99]).round(2).tolist() for d in (True,False)}
print('ordinary pixels d_anom p50,p95,p99 day/night',q)
F=C.label.values==1; f=C[F]; kf=k[F]
nb=np.stack([look(kf+dr*10000+dc,da) for dr in range(-2,3) for dc in range(-2,3)],1).reshape(-1,5,5)
nl=np.stack([look(kf+dr*10000+dc,lab,0) for dr in range(-2,3) for dc in range(-2,3)],1).reshape(-1,5,5)
iso=nl.sum((1,2))==1
print('fire px',len(f),'isolated',int(iso.sum()))
for name,m in (('day',f.day.values),('night',~f.day.values)):
    print('mean d_anom around ISOLATED fire px (rows N->S, cols W->E)',name,int((iso&m).sum())); print(np.nanmean(nb[iso&m],0).round(2))
n3=nb[:,1:4,1:4]; l3=nl[:,1:4,1:4]
ok=np.isfinite(n3).all((1,2)); mx=np.nanmax(np.where(np.isfinite(n3),n3,-99),(1,2))
amx=np.where(np.isfinite(n3),n3,-99).reshape(-1,9).argmax(1); hl=l3.reshape(-1,9)[np.arange(len(l3)),amx]
for name,m in (('day',f.day.values),('night',~f.day.values)):
    vis=m&ok&(mx>q[name=='day'][2])
    print(name,'3x3 has a clearly hot px:',round(vis.sum()/(m&ok).sum(),3),'| of those, hottest px IS labelled fire:',round(hl[vis].mean(),3),
      '| isolated only: hottest is the labelled px',round((amx[vis&iso]==4).mean(),3),'chance .11')
# visibility at the labelled px by the size of the whole fire
f=f.assign(vis=da[F]>np.where(f.day,q[True][2],q[False][2]),vis95=da[F]>np.where(f.day,q[True][1],q[False][1]),b=pd.cut(f.cluster_frp,[-1,5,10,50,100,1e9],labels=['<5','5-10','10-50','50-100','>=100']))
print('SHARE OF FIRE PX hotter than 99% / 95% of ordinary px'); print(f.groupby(['day','b'],observed=True).agg(n=('vis','size'),v99=('vis','mean'),v95=('vis95','mean')).round(2))
cl=f.groupby(['pid','cluster'],observed=True).agg(vis=('vis','max'),b=('b','first'),day=('day','first'))
print('PER FIRE (any labelled px)'); print(cl.groupby('b',observed=True).vis.agg(['size','mean']).round(2)); print('all fires',round(cl.vis.mean(),3),'all px',round(f.vis.mean(),3))
print('fire px with 1 VIIRS point',round((f.n_viirs==1).mean(),3),'under NOAA cloud flag',round(f.fdc_cloud.mean(),3),'| ordinary px cloud flag',round(N.fdc_cloud.mean(),3))
# neighbours labelled 'no fire'
Z=(C.label.values==0)&(C.label_near.values==1); z=C[Z]
hot=z.d_anom.values>np.where(z.day,q[True][2],q[False][2])
kz=k[Z]; best=np.nanmax(np.stack([np.where(look(kz+dr*10000+dc,lab,0)==1,look(kz+dr*10000+dc,da),np.nan) for dr in(-1,0,1) for dc in(-1,0,1)],1),1)
print('neighbours labelled 0:',len(z),'clearly hot:',int(hot.sum()),round(hot.mean(),3),'| clearly hot AND hotter than every labelled fire px touching it:',int((hot&(z.d_anom.values>best)).sum()))
