"""Our systems with the ruler of the best published GOES study (Vanunu et al. 2026, arXiv 2610.01994): per 2 km pixel, one image at the VIIRS pass,
a hit = something within 3 x 3 pixels; recall by k = VIIRS points inside the pixel. Argentina, 30 development days."""
import sys,os,pickle
sys.path.insert(0,"pipeline"); import numpy as np,pandas as pd,s5_4_new_days as N
from scipy.ndimage import maximum_filter
C,S,al=N.C,N.S,N.alerts; OUT=os.path.join(os.path.dirname(os.path.abspath(__file__)),"same")
R=N.J.join(*[rf"C:\fires-data\kaggle\runs\fires-followup-{v.lower()}\out\followup\{v}_dev.parquet" for v in("R03","R04")]); R["date"]=R.date.astype(str)
days=pd.read_csv(C.RESULTS/"stage3"/"days.csv"); rec=[]; real=S.labels2.pass_labels
def keep(*a,**k):
    x=real(*a,**k); r,c=np.nonzero(x["n_viirs"]); rec.append(pd.Series(x["n_viirs"][r,c],index=r*10000+c)); return x
S.labels2.pass_labels=keep
for b in sys.argv[1].split(","):
    f=rf"{OUT}\{b}.pkl"
    if os.path.exists(f): continue
    rec.clear(); w,D=C.load_block(b,"W02","dev_v3c",R[R.date.isin(days[days.block==b].date)]); assert len(rec)==len(w.passes)
    px=w.px[b]; sh=w.shape
    A={"W02 >2 one image":al.alert_pixels(px,"W02",2.0,sh,"first"),"W02 >0.5 one image":al.alert_pixels(px,"W02",0.5,sh,"first"),"live (2 of 3)":al.alert_pixels(px,"W02",2.0,sh,"2of3"),
       "new rule":al.alert_pixels(C.stream(D,N.VARIANTS[1]),"REV",.5,sh,"first"),"E13":al.alert_pixels(px,"E13",C.H.E13_THR,sh,"first"),
       "NOAA all codes":al.alert_pixels(px,"fdc_fire",0,sh,"first"),"NOAA high confidence":al.alert_pixels(px,"fdc_fire",S.NOAA_STRICT,sh,"first")}
    P=[];Q=[]
    for p,k in zip(w.passes,rec):
        i=int(np.argmin(np.abs(w.scans[b]-p["ts"]))); cl=np.unpackbits(w.cloud[b][i])[:sh[0]*sh[1]].reshape(sh).astype(bool)
        fk=k.reindex(p["fr"]*10000+p["fc"]).values; clear=~cl[p["fr"],p["fc"]]
        for n,a in A.items():
            g=a[a.ts==p["ts"]]; m=np.zeros(sh,bool); m[g.row.values,g["col"].values]=True; am=m&p["use"]
            P.append((n,b,p["day"],p["ts"],int(am.sum()),int((am&p["near"]).sum()),int((am&~cl).sum()),int((am&~cl&p["near"]).sum())))
            Q.append(pd.DataFrame({"n":n,"ts":p["ts"],"k":fk,"clear":clear,"hit":maximum_filter(m,size=3)[p["fr"],p["fc"]]}))
    pickle.dump((pd.DataFrame(P,columns=["n","b","day","ts","al","tp","alc","tpc"]),pd.concat(Q)),open(f,"wb")); print(b,"done",flush=True)
