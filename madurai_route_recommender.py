import pandas as pd, numpy as np, networkx as nx
WEIGHTS={'Fastest': {'travel_time_min': 0.7, 'transfers': 0.1, 'walking_distance_km': 0.2}, 'Cheapest': {'fare': 0.7, 'travel_time_min': 0.1, 'transfers': 0.05, 'walking_distance_km': 0.15}, 'Least Waiting': {'waiting_time_min': 0.7, 'travel_time_min': 0.1, 'transfers': 0.1, 'walking_distance_km': 0.1}, 'Fewest Transfers': {'transfers': 0.7, 'travel_time_min': 0.15, 'walking_distance_km': 0.15}, 'Balanced': {'travel_time_min': 0.34, 'fare': 0.22, 'waiting_time_min': 0.16, 'transfers': 0.14, 'walking_distance_km': 0.14}}
def inverse_minmax(s):
    x=pd.to_numeric(s,errors="coerce")
    if x.notna().sum()==0:return pd.Series(np.nan,index=s.index)
    lo,hi=x.min(),x.max()
    return pd.Series(1.0,index=s.index) if lo==hi else 1-(x-lo)/(hi-lo)
def score_candidates(df,preference="Balanced"):
    w=WEIGHTS.get(preference,WEIGHTS["Balanced"])
    av={c:v for c,v in w.items() if c in df.columns and pd.to_numeric(df[c],errors="coerce").notna().any()}
    total=sum(av.values()) or 1
    out=df.copy();out["score"]=0.0
    for c,v in av.items():out["score"]+=(v/total)*inverse_minmax(out[c]).fillna(0)
    out["rank"]=out["score"].rank(method="first",ascending=False).astype(int)
    out=out.sort_values(["score","travel_time_min"],ascending=[False,True],na_position="last")
    return out
def generate_candidate_paths(G,source,target,max_hops=8):
    return list(nx.all_simple_paths(G,source,target,cutoff=max_hops))
