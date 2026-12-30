"""Of the live model's alerts on 23-29 December that NASA confirmed, how many did the new rule also send, counting every alert pixel (not only events that count as new)?"""
import sys; sys.path[:0]=["src","pipeline"]
import glob,numpy as np,pandas as pd,s5_4_new_days as T
from pathlib import Path
C,S,al=T.C,T.S,T.alerts; K=r"C:\fires-data\kaggle\runs"; d=Path(r"C:\fires-data\new_days\flat"); D=T.DAYS
read=lambda k: pd.concat([pd.read_parquet(d/f"{x}_{k}.parquet") for x in D],ignore_index=True)
area=np.load(S.S2/"masks_s3.npz")["arg"]; R=T.reviewers(read("looks"),K+r"\fires-followup-r03\out\followup\R03.lgb.txt",K+r"\fires-followup-r04\out\followup\R04.lgb.txt")
px=C.only_argentina(read("pixels").drop_duplicates(["scan","row","col"]),"W02",area); al.binary_dilation=C.widen
days=[T.Day(px,"W02",x,int(pd.Timestamp(x).timestamp())+10800,area.shape,R,warm=x==D[0]) for x in D]
a=al.alert_pixels(C.stream(days,T.VARIANTS[1]),"REV",.5,area.shape,"first"); a.to_pickle(r"C:\fires-data\new_days\new_rule_pixels.pkl")
L=pd.read_csv("results/stage5/new_days/new_days_live.csv"); L=L[L.real].copy(); P=[]
for n in ("VIIRS_NOAA-20","VIIRS_NOAA-21","MODIS"):
    q=pd.concat([pd.read_csv(f) for f in sorted(glob.glob(rf"C:\fires-data\live_check\{n}_7d*.csv"))]).drop_duplicates(["latitude","longitude","acq_date","acq_time"]); c=q.confidence.astype(str)
    q=q[(pd.to_numeric(c,errors="coerce")>=30) if n=="MODIS" else ~c.isin(["l","low"])]; P.append(q.assign(ts=T.secs(pd.to_datetime(q.acq_date+" "+q.acq_time.astype(str).str.zfill(4),format="%Y-%m-%d %H%M"))))
P=pd.concat(P); f,lag=[],[]
for e in L.itertuples():
    q=P[P.ts.between(e.start,e.start+43200)]; f.append(q.frp[al.km(e.lat,e.lon,q.latitude.values,q.longitude.values)<=6].max())
    b=a[a.ts.between(e.start-7200,e.end+7200)]; j=al.km(e.lat,e.lon,b.lat.values,b.lon.values)<=6; lag.append((b.ts.values[j].min()-e.start)/60 if j.any() else np.nan)
L["frp"],L["lag"]=f,lag; L["mw"]=pd.cut(L.frp,[0,10,50,1e9],labels=["<10","10-50",">=50"])
print(L.groupby("mw",observed=False).agg(n=("lag","size"),also=("lag","count"))); print("all",len(L),L.lag.count(),"frp unknown",L.frp.isna().sum()); print("minutes after live (negative = before)",L.lag.quantile([.1,.25,.5,.75,.9]).to_dict())
print(L[L.lag.isna()].sort_values("frp",ascending=False)[["start","lat","lon","n_px","frp","hour"]].head(6)); L.to_csv(r"C:\fires-data\new_days\live_confirmed_kept.csv",index=False)
