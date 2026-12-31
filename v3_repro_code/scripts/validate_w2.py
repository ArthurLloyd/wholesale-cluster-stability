from pathlib import Path
import pandas as pd,numpy as np,hashlib,json
v=Path(__file__).resolve().parents[1]
m=v/'p0_multiseed';p=v/'p1_perturbations';c=v/'p0_customer_drift'
r=next((v/'p0_repro_baseline').glob('wholesale-cluster-*'))/'复跑_20261228_204046'
ref=pd.read_csv(r/'参考成员.csv').cluster.values
for root in [m,p,c,v/'figures']:
 meta=json.loads(next(root.glob('*_meta.json')).read_text(encoding='utf8'))
 for group in ['inputs','outputs']:
  for path,h in meta[group].items():
   assert hashlib.sha256((root/path).read_bytes()).hexdigest()==h,path
 print(root.name,'hashes verified')
t=pd.read_csv(p/'perturb_rounds.csv')
for seed,g in t.groupby('seed'):
 z=np.load(p/f'evidence_s{seed}.npz')
 for i,(_,row) in enumerate(g.iterrows()):
  b=i//4;h=i%4
  rng=np.random.default_rng(row.draw_seed)
  if h<2:
   ix=z['rows'][b,:278] if h==0 else z['rows'][b,278:]
   assert np.array_equal(rng.choice(440,len(ix),replace=False),ix)
  else:assert np.array_equal(rng.standard_normal((440,6)),z['Z'][b])
  y=z['labels'][b,h]
  for k in (1,2,3):
   a=ref==k;w=y==k
   assert abs((a&w).sum()/(a|w).sum()-row[f'j{k}'])<1e-12
   if h<2:
    mask=np.isin(np.arange(440),ix)
    for key,sel in [('oob',~mask),('inbag',mask)]:
     assert abs((a&w&sel).sum()/((a|w)&sel).sum()-row[f'{key}_j{k}'])<1e-12
print('2400 rows verified: full, in-bag, OOB J and RNG draws')
L=np.load(c/'base2026_labels_full.npy')
cs=pd.read_csv(m/'multiseed_cluster_summary.csv')
fs=pd.read_csv(m/'multiseed_sensitivity_summary.csv')
assert len(cs)==30 and len(fs)==60
b=cs.iloc[:3].copy()
from sklearn.metrics import adjusted_rand_score
for i in range(3):
 y=L==i+1;a=ref==i+1
 j=(y&a).sum(1)/(y|a).sum(1)
 lo,med,hi=np.quantile(j,[.1,.5,.9])
 b.loc[i]=[2026,i+1,med,lo,hi,(j<.65).sum(),int(med>=.8 and lo>=.65),int(med>=.75 and lo>=.6),int(med>=.7 and lo>=.55),np.median([adjusted_rand_score(ref,x) for x in L])]
f=v/'appendix_tables';f.mkdir(exist_ok=True)
pd.concat([b,cs]).to_csv(f/'B1.csv',index=False,encoding='utf-8-sig')
fs.pivot(index='seed',columns='feature',values='flag').to_csv(f/'B2.csv',encoding='utf-8-sig')
print(b.to_string(index=False))
print('PASS')
