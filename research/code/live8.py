import sys, io, json
from pathlib import Path
sys.path.insert(0, "src"); sys.path.insert(0,"pipeline")
import numpy as np, pandas as pd
import s5_2_trial_check as T
from fires import alerts
from fires.config import DATA
S=Path(__file__).parent/"live"; H=3600
pts=[]
for name,u in T.SETS.items():
    f=S/f"{name.replace(' ','_')}_7d.csv"
    if not f.exists(): T.csv(T.FIRMS+u.format("7d")).to_csv(f,index=False)
    d=pd.read_csv(f); c=d.confidence.astype(str)
    d=d[(pd.to_numeric(c,errors="coerce")>=30) if name=="MODIS" else ~c.isin(["l","low"])]
    t=pd.to_datetime(d.acq_date+" "+d.acq_time.astype(str).str.replace(":","").str.zfill(4),format="%Y-%m-%d %H%M")
    pts.append(pd.DataFrame({"lat":d.latitude,"lon":d.longitude,"frp":d.frp,"sat":name,"ts":t.values.astype("datetime64[s]").astype("int64")}))
    print(name,len(d),t.min(),t.max())
P=pd.concat(pts,ignore_index=True)
z=np.load(DATA/"stage2"/"masks_s3.npz")
px=pd.concat([pd.read_csv(f) for f in sorted((S/"days").glob("*.csv"))],ignore_index=True)
px["scan"]=pd.to_datetime(px.scan).dt.tz_localize(None)
im=pd.read_csv(S/"images.csv"); print(im.status.str[:22].value_counts())
ok=im[im.status=="ok"]; delay=(pd.to_datetime(ok.finished)-pd.to_datetime(ok.scan)).dt.total_seconds()/60-7
print("delay",delay.describe(percentiles=[.5,.9]).round(1).to_dict())
al,E=alerts.events(alerts.alert_pixels(px,"W02",2.0,z["arg"].shape,"2of3"),z["arg"].shape)
E=E[E.new & z["arg"][E.row.values,E["col"].values]]
A=al.merge(px.assign(ts=px.scan.values.astype("datetime64[s]").astype("int64"))[["ts","row","col","W02"]],on=["ts","row","col"])
rows=[]
for e in E.itertuples():
    g=al[(al.event==e.event)&(al.ts<=e.start+H)]
    d=np.min([alerts.km(la,lo,P.lat.values,P.lon.values) for la,lo in zip(g.lat,g.lon)],axis=0)
    n=P[d<=5]; af=n[(n.ts>=e.start)&(n.ts<=e.start+12*H)]; be=n[(n.ts<e.start)&(n.ts>=e.start-12*H)]
    rows.append(dict(start=pd.Timestamp(e.start,unit="s"),lat=e.lat,lon=e.lon,row=e.row,col=e.col,images=e.images,hot=bool(z["hot"][e.row,e.col]),
      real=len(af)>0,before=len(be)>0,frp=n.frp.max() if len(n) else np.nan,score=A[A.event==e.event].W02.max(),npx=int((al.event==e.event).sum())))
t=pd.DataFrame(rows); t["hour"]=(t.start.dt.hour-3)%24
t.to_csv(S/"alerts8.csv",index=False)
lo=pd.Timestamp(P.ts.min(),unit="s"); hi=pd.Timestamp(P.ts.max(),unit="s")-pd.Timedelta(hours=12)
print("all new",len(t),"span",t.start.min(),t.start.max())
c=t[(t.start>=lo)&(t.start<=hi)]
days=(min(hi,c.start.max())-max(lo,c.start.min())).total_seconds()/86400
print("checkable",len(c),"days",round(days,2),"per day",len(c)/days,"real",c.real.mean(),"unconf/day",(~c.real).sum()/days,"before only",(c.before&~c.real).sum())
for k,b in (("hour",pd.cut(c.hour,[-1,6,8,11,14,18,23])),("score",pd.cut(c.score,[0,2.5,3,3.5,4,5,99])),("images",pd.cut(c.images,[0,1,2,4,8,999])),("lat",pd.cut(c.lat,[-60,-40,-34,-28,-20])),("hot",c.hot)):
    print(c.groupby(b,observed=True).agg(n=("real","size"),real=("real","mean"),unconf=("real",lambda x:(~x).sum())).round(2))
u=c[~c.real]; q=u.assign(a=u.lat.round(1),o=u.lon.round(1)).groupby(["a","o"]).agg(n=("lat","size"),d=("start",lambda s:s.dt.date.nunique())).sort_values("n",ascending=False); print(q.head(12))
F=P[(P.ts>P.ts.min()+12*H)]
