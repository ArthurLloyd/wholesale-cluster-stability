"""Exploratory post hoc geometry, not a change to the prespecified decision rule."""
from pathlib import Path
from time import perf_counter
start=perf_counter()
import numpy as np,pandas as pd
from scipy.spatial.distance import cdist
from scipy.stats import spearmanr
from sklearn.preprocessing import StandardScaler
import json,sys,hashlib,platform
D=Path(__file__).resolve().parent
source=D/'data/customer_stability_440.csv'
t=pd.read_csv(source)
fields=['Fresh','Milk','Grocery','Frozen','Detergents_Paper','Delicassen']
assert list(t.row)==list(range(1,441))
X=StandardScaler().fit_transform(np.log1p(t[fields].to_numpy(float)))
ref=t.original.to_numpy()-1
C=np.stack([X[ref==k].mean(0) for k in range(3)])
dist=cdist(X,C)
assert np.array_equal(dist.argmin(1),ref)
wss=np.square(X-C[ref]).sum()
assert np.isclose(wss,1553.339538040625,atol=1e-8,rtol=0)
near=np.argsort(dist,axis=1)
u=t[['row','original','tier','base_freq_all','ms10_mean_freq_all']].copy()
u['runner_up']=near[:,1]+1
u['d1'],u['d2']=np.sort(dist,axis=1)[:,:2].T
u['gap']=u.d2-u.d1
u['target_gap']=np.abs(dist[:,0]-dist[:,1:].min(1))
assert np.allclose(u.gap[ref==0],u.target_gap[ref==0])
u.to_csv(D/'geometry_rows.csv',index=False,encoding='utf-8-sig')
rows=[]
for s,mask in [('1',ref==0),('2',ref==1),('3',ref==2),('2+3',ref!=0)]:
 g=u[mask]
 for key in ['gap','target_gap']:
  rows.append(dict(group=s,n=len(g),metric=key,median=g[key].median(),rho_base=spearmanr(g[key],g.base_freq_all).statistic,rho_ms10=spearmanr(g[key],g.ms10_mean_freq_all).statistic))
out=pd.DataFrame(rows)
out.to_csv(D/'geometry_summary.csv',index=False,encoding='utf-8-sig')
print(out.to_string(index=False))
print(u.groupby('tier').gap.median())
print('WSS',wss,'Python',platform.python_version(),'elapsed',perf_counter()-start,'s','input sha256',hashlib.sha256(source.read_bytes()).hexdigest())
