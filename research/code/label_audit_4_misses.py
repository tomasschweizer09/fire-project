# E13 on validation fire pixels: found or missed, by whether GOES shows heat there
import sys,json,numpy as np,pandas as pd,lightgbm as lgb,pyarrow.parquet as pq
sp=sys.argv[1]; S2='C:/fires-data/stage2/'
P=pd.read_parquet(sp+'/pid.parquet'); P=P[P.split=='val'].iloc[::2]
b=lgb.Booster(model_file=S2+'E13.lgb.txt'); feats=b.feature_name(); thr=json.load(open('results/model_v2/frozen_threshold.json'))['threshold']
meta=['row','col','label','label_near','cluster','cluster_frp','cand','w']
D=[]
for i,p in P.pass_id.items():
    d=pd.read_parquet(S2+f'tables/{p}.parquet',columns=list(dict.fromkeys(meta+feats+['day','d_anom'])),filters=[('cand','=',True)]); d['pid']=i; D.append(d)
D=pd.concat(D,ignore_index=True); D['s']=b.predict(D[feats].values,raw_score=True,num_threads=2)
N=pd.read_parquet(sp+'/neg.parquet'); q=N.groupby('day').d_anom.quantile(.99)
k=(D.pid.values.astype('int64')*10000+D.row.values)*10000+D['col'].values; o=np.argsort(k); D=D.iloc[o].reset_index(drop=True); k=k[o]
f=D[D.label==1]; kf=k[f.index]
def look(kk,a):
    i=np.minimum(np.searchsorted(k,kk),len(k)-1); return np.where(k[i]==kk,a[i],-np.inf)
s=np.max([look(kf+r*10000+c,D.s.values) for r in(-1,0,1) for c in(-1,0,1)],0); h=np.max([look(kf+r*10000+c,D.d_anom.values.astype(float)) for r in(-1,0,1) for c in(-1,0,1)],0)
f=f.assign(found=s>thr,own=f.d_anom>f.day.map(q),around=h>f.day.map(q).values)
print('val fire px',len(f),'recall 3x3',round(f.found.mean(),3)); print(f.groupby('around').found.agg(['size','mean']).round(3)); print(f.groupby('own').found.agg(['size','mean']).round(3))
m=f[~f.found]; print('missed px where GOES shows no clear heat in 3x3:',round((~m.around).mean(),3),'; at the px itself:',round((~m.own).mean(),3))
