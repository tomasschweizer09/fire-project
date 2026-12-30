"""Afternoon check that doesn't use NOAA: real spots (VIIRS/MODIS) of the detector, seen or not by NOAA. Which are sent within 60 min?"""
import sys,pickle,glob,os
sys.path[:0]=["pipeline","src",r"C:\fires-data\stage4_errors\policy"]
import numpy as np,pandas as pd,s4_scorecard as C
from fires.alerts import km
H=os.path.dirname(os.path.abspath(__file__)); D={}
for f in sorted(glob.glob(H+r"\pol2\dev*.pkl")):
    p,V=pickle.load(open(f,"rb")); nm={v["name"]:i for i,v in enumerate(V)}; nm.update(live="w02_alone",det="detector_alone",noaa="noaa_strict")
    for n in("live","CAND","N75_0.3","N75_0.4","T4_0.4","det","noaa"): D.setdefault(n,[]).append(p["tables"][nm[n]]["E"])
D={k:pd.concat(v,ignore_index=True) for k,v in D.items()}
ref=D["det"]; ref=ref[ref.status=="real"].reset_index(drop=True); ref["h"]=((ref.start//3600)-3)%24
def near(e,b=86400,a=3600):
    o=[]
    for r in ref.itertuples():
        g=e[(e.start>=r.start-b)&(e.start<=r.start+a)]; o.append(len(g)>0 and km(r.lat,r.lon,g.lat.values,g.lon.values).min()<=7)
    return np.array(o)
ref["noaa"]=near(D["noaa"],a=6*3600)
for n in("live","CAND","N75_0.4","N75_0.3","T4_0.4"): ref[n]=near(D[n]); ref[n+"_6h"]=near(D[n],a=6*3600)
B=pd.cut(ref.h,[-1,6,14,16,19,23],labels=["0-6","7-14","15-16","17-19","20-23"])
c=["live","CAND","N75_0.4","N75_0.3","T4_0.4"]
for t,m in(("NOT seen by NOAA",~ref.noaa),("seen by NOAA",ref.noaa)):
    print(t); print(pd.concat([ref[m].groupby(B[m],observed=True).size().rename("spots"),ref[m].groupby(B[m],observed=True)[c].sum(),ref[m].groupby(B[m],observed=True)[[x+"_6h" for x in c]].sum()],axis=1).to_string())
print("NOAA strict: not real a day, 2of3",len(D["noaa"]), "all sent real",{n:int((D[n].status=="real").sum()) for n in D})
