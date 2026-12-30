"""Ceiling: of the fires one NASA VIIRS sees over Argentina, how many does the NEXT VIIRS (another satellite, ~50 min apart) see? By fire size.
Same 30 development days as our scorecard. A fire = points of one pass less than 4 km apart. Seen = a point of the other pass within 5 km (as our 'confirmed')
or 2.5 km (closer to our pixel match)."""
import pandas as pd,numpy as np
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
D=pd.read_csv("results/stage3/days.csv"); D=D[(D.set=="dev")&D.scored].date
V=[]
for d in D:
    a=pd.Timestamp(d)+pd.Timedelta(hours=3); V.append(pd.read_parquet(r"C:\fires-data\stage2\viirs_points.parquet",columns=["lat","lon","t","sat","frp","confidence","type","arg","pass_id"],filters=[("t",">=",a),("t","<",a+pd.Timedelta(days=1)),("type","==",0)]))
V=pd.concat(V); V=V[V.confidence.astype(str)!="l"]; print(len(V),V.sat.value_counts().to_dict())
xy=lambda d:6371*np.c_[np.cos(np.radians(d.lat))*np.cos(np.radians(d.lon)),np.cos(np.radians(d.lat))*np.sin(np.radians(d.lon)),np.sin(np.radians(d.lat))]
P={k:g for k,g in V.groupby("pass_id",observed=True)}; T={k:g.t.median() for k,g in P.items()}; O=pd.read_parquet(r"C:\fires-data\stage2\passes.parquet",columns=["pass_id","sat","t_med","t_node_s","ltan","day"]).set_index("pass_id")
import sys; sys.path.insert(0,"src"); from fires import orbit,labels2
rows=[]
for k,g in P.items():
    g=g[g["arg"]]
    if not len(g): continue
    X=xy(g); i,j=np.array(cKDTree(X).query_pairs(4,output_type="ndarray")).reshape(-1,2).T; n,c=connected_components(coo_matrix((np.ones(len(i)),(i,j)),(len(g),len(g))),directed=False)
    for m,h in P.items():
        dt=(T[m]-T[k]).total_seconds()/60
        if m==k or not 20<=abs(dt)<=75: continue
        q=O.loc[m]; tr=cKDTree(xy(h)); e,_=tr.query(X)
        lat=g.groupby(c).lat.mean().values; lon=g.groupby(c).lon.mean().values
        xt,_=orbit.view_grid(lat,lon,q.t_node_s,q.ltan,bool(q.day)); ok=np.abs(xt)<=1200    # well inside the other satellite's view
        z=pd.DataFrame({"c":c,"e":e,"frp":g.frp.values}).groupby("c").agg(e=("e","min"),frp=("frp","max"),n=("e","size")); z["ok"]=ok; z["dt"]=dt; z["day"]=bool(q.day); rows.append(z[z.ok])
R=pd.concat(rows); b=pd.cut(R.frp,[-1,5,10,50,100,1e9],right=False,labels=["<5","5-10","10-50","50-100",">=100"])
print("pairs fire/other pass",len(R),"min apart",R.dt.abs().median())
for n,m in (("all",R.e>-1),("day",R.day),("night",~R.day)): print(n,"seen 5 km",round((R.e[m]<=5).mean(),3),"2.5 km",round((R.e[m]<=2.5).mean(),3),"n",int(m.sum()))
print(R.assign(s5=R.e<=5,s25=R.e<=2.5).groupby(b,observed=True)[["s5","s25"]].agg(["mean","size"]).round(3).to_string())
