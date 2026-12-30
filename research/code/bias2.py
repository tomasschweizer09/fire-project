import sys,glob
sys.path.insert(0,"src")
import pandas as pd,numpy as np,pyarrow.parquet as pq,lightgbm as lgb
pd.set_option("display.width",230); pd.set_option("display.max_columns",60)
m=lgb.Booster(model_file=r"C:\fires-data\stage2\W02.lgb.txt"); F=m.feature_name()
fs=sorted(glob.glob(r"C:\fires-data\stage2\harvest\*.parquet")); print(fs); L=[]
for f in fs:
    n=pq.ParquetFile(f).schema_arrow.names
    c=[x for x in dict.fromkeys(F+["scan","row","col","W02","fdc_fire"]) if x in n]
    d=pq.read_table(f,columns=c,filters=[("d_anom",">",4)]).to_pandas(); d["u"]=pd.to_datetime(d.scan).dt.hour+pd.to_datetime(d.scan).dt.minute/60; L.append(d[(d.u>=13)&(d.u<23)])
d=pd.concat(L,ignore_index=True); print(len(d),[x for x in F if x not in d])
d["lh"]=(d.u-3).astype(int)
b=pd.cut(d.d_anom,[4,6,8,12,20,60])
print("mean W02 for the same heat anomaly, by local hour"); print(d.pivot_table(index=b,columns="lh",values="W02",aggfunc="median",observed=True).round(2).to_string())
print("share W02>2"); print(d.assign(y=d.W02>2).pivot_table(index=b,columns="lh",values="y",observed=True).round(2).to_string()); print(d.pivot_table(index=b,columns="lh",values="y" if "y" in d else "W02",aggfunc="size",observed=True).to_string())
if set(F)<=set(d):
    base=d[d.W02>-2].sample(min(60000,int((d.W02>-2).sum())),random_state=0)
    ref=d.groupby(["scan"]).sza.mean()
    X=base[F].astype("float32"); print("check",np.abs(m.predict(X.values,raw_score=True,num_threads=2)-base.W02).max())
    print("same pixels, only the sun height changed: median W02 (rows: real local hour, columns: sza given)")
    out={}
    for s in(15,25,35,45,55,65,75):
        Y=X.copy(); Y["sza"]=s; out[s]=m.predict(Y.values,raw_score=True,num_threads=2)
    o=pd.DataFrame(out); o["now"]=base.W02.values; o["lh"]=base.lh.values; print(o.groupby("lh").median().round(2).to_string()); print((o.drop(columns="lh")>2).groupby(o.lh).sum().to_string()); print(base.groupby("lh").sza.median().round(0).to_dict())
g=pd.Series(m.feature_importance("gain"),F).sort_values(ascending=False); print((g/g.sum()).round(3).head(14).to_dict())
