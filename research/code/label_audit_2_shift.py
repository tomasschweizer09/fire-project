# sub-pixel shift between VIIRS points and GOES heat, night, isolated fires with clear heat
import sys,numpy as np,pandas as pd
sys.path.insert(0,'src'); from fires import goes
sp=sys.argv[1]; S2='C:/fires-data/stage2/'
C=pd.read_parquet(sp+'/cand.parquet',columns=['pid','row','col','lat','lon','vza','label','d_anom','day','goes','n_viirs'],filters=[('day','=',False)])
P=pd.read_parquet(sp+'/pid.parquet').pass_id
key=lambda p,r,c:(p.astype('int64')*10000+r)*10000+c
k=key(C.pid.values,C.row.values.astype('int64'),C['col'].values.astype('int64')); o=np.argsort(k); C=C.iloc[o].reset_index(drop=True); k=k[o]
def look(kk,a,fill):
    i=np.minimum(np.searchsorted(k,kk),len(k)-1); return np.where(k[i]==kk,a[i],fill)
f=C[C.label==1]; kf=k[f.index]; off=[(r,c) for r in range(-2,3) for c in range(-2,3)]
D=np.stack([look(kf+r*10000+c,C.d_anom.values.astype(float),np.nan) for r,c in off],1); L=np.stack([look(kf+r*10000+c,C.label.values,0) for r,c in off],1)
m=(L.sum(1)==1)&np.isfinite(D).all(1)&(np.nanmax(np.where(np.isfinite(D),D,-9),1)>5)
f=f[m]; D=np.clip(D[m]-1,0,None); R=np.array(off)
f=f.assign(hr=(D*R[:,0]).sum(1)/D.sum(1),hc=(D*R[:,1]).sum(1)/D.sum(1))
gz=np.load(S2+'grid.npz'); G=goes.Grid.from_saved(*gz['proj'],gz['x'],gz['y']); r0,c0=int(gz['rows'][0]),int(gz['cols'][0])
ids=P.loc[f.pid.unique()].tolist()
V=pd.read_parquet(S2+'viirs_points.parquet',columns=['lat','lon','pass_id','frp','confidence','type'],filters=[('pass_id','in',ids)])
V=V[(V.confidence.astype(str)!='l')&(V.type==0)]
gx,gy=G.fwd.transform(V.lon.values.astype(float),V.lat.values.astype(float))
V['fc']=(gx/G.h-G.x[0])/(G.x[1]-G.x[0])-c0; V['fr']=(gy/G.h-G.y[0])/(G.y[1]-G.y[0])-r0
V['row']=np.rint(V.fr).astype(int); V['col']=np.rint(V.fc).astype(int); V['pid']=V.pass_id.astype(str).map({p:i for i,p in P.items()})
g=V.groupby(['pid','row','col'])[['fr','fc']].mean().reset_index()
f=f.merge(g,on=['pid','row','col']); f['dr']=f.row+f.hr-f.fr; f['dc']=f['col']+f.hc-f.fc
f['sr']=f.fr-f.row
print('matched',len(f),'corr heat vs VIIRS position inside pixel: rows',round(np.corrcoef(f.sr,f.hr)[0,1],2),'cols',round(np.corrcoef(f.fc-f['col'],f.hc)[0,1],2))
f['zone']=np.where((f.lon<-68.5)&(f.lat<-22),'Andes/west',np.where(f.lat<-35,'south',np.where(f.lat<-25,'centre','north')))
print('shift in GOES px (+ = heat further south / east than VIIRS)')
print(f.groupby(['goes','zone'])[['dr','dc']].agg(['size','median']).round(2)); print(f[['dr','dc']].describe().round(2))
