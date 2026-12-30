import glob,pickle,sys,os,pandas as pd,numpy as np
H=os.path.dirname(os.path.abspath(__file__)); X=[pickle.load(open(f,"rb")) for f in sorted(glob.glob(H+"/same/dev*.pkl"))]
P=pd.concat([x[0] for x in X]); Q=pd.concat([x[1] for x in X]); print(len(X),"blocks",P.drop_duplicates(["b","ts"]).shape[0],"passes")
rows=[]
for n in P.n.unique():
    p=P[P.n==n]; q=Q[Q.n==n]
    for how,al,tp,z in (("all",p.al.sum(),p.tp.sum(),q),("clear sky",p.alc.sum(),p.tpc.sum(),q[q.clear])):
        pr=tp/max(al,1); r=z.hit.mean(); g=lambda m:round(float(z.hit[m].mean()),2)
        h=((pd.to_datetime(z.ts,unit="s").dt.hour-3)%24); 
        rows.append(dict(system=n,sky=how,precision=round(pr,2),recall=round(r,2),F1=round(2*pr*r/(pr+r),2),k1=g(z.k==1),k2=g(z.k==2),k3_4=g(z.k.between(3,4)),k5=g(z.k>=5),k5_exact=g(z.k==5),day=g(h.between(6,20)),night=g(~h.between(6,20)),fire_px=len(z)))
T=pd.DataFrame(rows).sort_values(["sky","F1"]); print(T.to_string(index=False)); T.to_csv(sys.argv[1],index=False)
z=Q[Q.n=="live (2 of 3)"]; print("k share",z.k.clip(upper=5).value_counts(normalize=True).sort_index().round(3).to_dict())
