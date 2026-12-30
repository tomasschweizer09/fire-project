"""Training days only: adds to each look what the satellites saw before it, and whether a clear look came while it still alarmed."""
import sys,glob,os; sys.path.insert(0,"pipeline"); import warnings; warnings.filterwarnings("ignore")
import pandas as pd,numpy as np
from concurrent.futures import ProcessPoolExecutor
import s4_2_examples as X
from fires import orbit,labels2
OUT=r"C:\fires-data\stage4_errors\looks_plus"
def one(f):
    X.F._setup([]); la,lo=X.F._c["lat"],X.F._c["lon"]
    L=pd.read_parquet(f); day=str(L.date.iloc[0]); a=pd.Timestamp(day)
    L["lat_"]=la[L.row.astype(int),L.col.astype(int)]; L["lon_"]=lo[L.row.astype(int),L.col.astype(int)]
    lo_,hi=a-pd.Timedelta(hours=14),a+pd.Timedelta(hours=44)
    T=X.points(lo_,hi).times(L.lat_.values,L.lon_.values); t=L.ts.values
    for h in (3,6,12): L[f"x_before{h}"]=[X.SC.any_in(x,s-h*3600,s) for x,s in zip(T,t)]
    P=pd.read_parquet(X.S2/"passes.parquet"); P=P[(P.t_med>=a)&(P.t_med<=hi)]
    end=L.groupby("event").ts.transform("max").values; nxt=np.full(len(L),np.inf); lag=np.full(len(L),np.inf)
    for p in P.itertuples():
        xt,tv=orbit.view_grid(L.lat_.values,L.lon_.values,p.t_node_s,p.ltan,bool(p.day)); ok=(np.abs(xt)<=labels2.OBS_XTRACK_KM)&(tv>=t)
        nxt=np.where(ok&(tv<nxt),tv,nxt)
    L["x_next_min"]=(nxt-t)/60; L["x_gap_after_last_min"]=(nxt-end)/60
    L.drop(columns=["lat_","lon_"]).to_parquet(os.path.join(OUT,os.path.basename(f))); return day,len(L)
if __name__=="__main__":
    os.makedirs(OUT,exist_ok=True)
    F=[f for f in sorted(glob.glob(r"C:\fires-data\kaggle\dl\looks_?\out\stage2\looks\*.parquet")+glob.glob(r"C:\fires-data\kaggle\dl\looks_?\out\looks\*.parquet")+glob.glob(r"C:\fires-data\kaggle\dl\looks_?\**\*.parquet",recursive=True)) if os.path.basename(f)<"2024"]
    F=list({os.path.basename(f):f for f in F}.values()); print(len(F))
    with ProcessPoolExecutor(3) as ex: n=sum(x[1] for x in ex.map(one,F))
    print("looks",n)
    D=pd.concat([pd.read_parquet(f,columns=["label","hour","x_before3","x_before12","x_next_min","x_gap_after_last_min","h_noaa_now"]) for f in glob.glob(OUT+r"\*.parquet")]); D["band"]=pd.cut(D.hour,[-1,5,9,12,14,16,19,23]); fl=D[D.label=="false"]
    print(fl.groupby("band").agg(n=("hour","size"),seen3h=("x_before3","mean"),seen12=("x_before12","mean"),next_look_h=("x_next_min",lambda v:v.median()/60),refuted_while_hot=("x_gap_after_last_min",lambda v:(v<=60).mean())).round(2).to_string()); print(D.groupby("band").label.apply(lambda v:(v=="real").mean()).round(2).to_dict())
