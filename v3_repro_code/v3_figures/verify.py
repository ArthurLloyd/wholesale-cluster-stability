"""Independent numerical checks; requires no imports from plotting code."""
from pathlib import Path
import subprocess,shutil,re
import numpy as np,pandas as pd
from PIL import Image
from scipy.stats import rankdata
from xml.etree import ElementTree as ET
D=Path(__file__).resolve().parent
def data(name):return pd.read_csv(D/'data'/(name+'.csv'))
def eq(x,y,tol=1e-10):np.testing.assert_allclose(x,y,rtol=0,atol=tol)
T=data('customer_stability_440');ref=data('参考成员').cluster.to_numpy()
eq(ref,T.original);eq(np.bincount(ref)[1:],[81,212,147])
B=np.load(D/'data/base2026_labels_full.npy')
M=np.load(D/'data/multiseed_labels_full.npy')
assert B.shape==(100,440) and M.shape==(10,100,440)
def J(y,k):
 a=y==k;b=ref==k
 return (a&b).sum(-1)/(a|b).sum(-1)
ctrl=data('配对明细')
eq(ctrl.重抽十次J,J(B,1),5.01e-8)
for key in ['单次','十次']:
 eq(ctrl[key+'J'],ctrl[key+'保留']/(81+ctrl[key+'新增']))
 assert (ctrl[key+'保留']+ctrl[key+'流失']==81).all()
assert [(ctrl[k]<.65).sum() for k in ['单次J','十次J','重抽十次J']]==[34,0,22]
S=data('multiseed_cluster_summary')
for k in [1,2,3]:
 g=S[S.cluster==k].sort_values('seed');eq(g.seed,np.arange(101,1011,101))
 j=J(M,k);q=np.quantile(j,.1,axis=1);med=np.median(j,axis=1)
 eq(q,g.j_p10);eq(med,g.j50);eq((j<.65).sum(1),g.n_low);eq(g.stable,((med>=.8)&(q>=.65)).astype(int))
print('F1/F2/S4 PASS: reference, 300 controls, 30 seed-cluster summaries')
ab=data('逐轮结果')
for n,g in ab[ab.scenario!='仅换初始化'].groupby('scenario'):
 eq(g.repeat,np.arange(1,101));eq(g.j1,g.retained/(81+g.added),5.01e-8)
 eq(g['drop'],J(B,1)-g.j1,1.01e-7)
print('F3 PASS: paired rows and drops')
eq(T.base_freq_all,(B==1).mean(0));eq(T.ms10_mean_freq_all,(M==1).mean(1).mean(0))
u=T[ref==1];eq([sum(u.base_freq_all>=.9),sum((u.base_freq_all<.9)&(u.base_freq_all>=.7)),sum(u.base_freq_all<.7)],[53,16,12])
d=data('drift_expansion_source').query('low').sort_values('repeat')
ix=np.flatnonzero(J(B,1)<.65);eq(d['repeat'],ix+1)
for k in [2,3]:eq(d[f'from{k}'],((B[ix]==1)&(ref==k)).sum(1))
eq(d.from2+d.from3,d.added);eq([d.from2.sum(),d.from3.sum()],[462,1241])
print('F4 PASS: rounds by descending count:',d.sort_values(['added','repeat'],ascending=[False,True])['repeat'].tolist())
x=np.log1p(T.iloc[:,-6:].values.astype(float));x=(x-x.mean(0))/x.std(0)
ds=np.array([np.linalg.norm(x-x[ref==k].mean(0),axis=1) for k in (1,2,3)]).T
eq(ds.argmin(1)+1,ref);eq(np.square(ds.min(1)).sum(),1553.339538040625,1e-8)
G=pd.read_csv(D/'geometry_rows.csv');eq(G.row,T.row);eq(G.base_freq_all,T.base_freq_all)
eq(G.gap,np.diff(np.sort(ds,axis=1)[:,:2],axis=1).ravel())
eq(G.target_gap,np.abs(ds[:,0]-ds[:,1:].min(1)))
for q in pd.read_csv(D/'geometry_summary.csv').itertuples():
 mask=(ref!=1) if q.group=='2+3' else (ref==int(q.group))
 for k,rho in [('base_freq_all',q.rho_base),('ms10_mean_freq_all',q.rho_ms10)]:
  eq(np.corrcoef(rankdata(G[q.metric][mask]),rankdata(T[k][mask]))[0,1],rho)
print('F5 PASS: geometry and 16 rank correlations')
P=data('perturb_rounds')
for q in data('perturb_compare_with_boot').itertuples():
 if q.mechanism=='Bootstrap-440':js=np.vstack([J(B,q.cluster),J(M[:5],q.cluster)])
 else:
  js=P[P.mechanism==q.mechanism].pivot(index='seed',columns='repeat',values='j'+str(q.cluster)).loc[[2026,101,202,303,404,505]].values
 assert js.shape==(6,100)
 p=np.quantile(js,.1,axis=1);eq([p[0],min(p[1:]),np.median(p[1:]),max(p[1:])],[q.base_j_p10,q.j_p10_min,q.j_p10_median,q.j_p10_max])
 eq(sum((p[1:]>=.65)&(np.median(js[1:],axis=1)>=.8)),q.pass_count)
F=data('全样本成员');eq(F.参考群,ref);eq(F.生鲜,T.Fresh)
eq(pd.crosstab(F.仅生鲜,F.参考群==1).values,[[13,34],[124,40],[222,7]])
for q in data('各群年度支出对照').itertuples():
 x=T.iloc[:, -6+['生鲜','牛奶','杂货','冷冻','清洁纸品','熟食'].index(q.品类)]
 eq((x[ref==q.群]>x.median()).mean(),q.高于占比,1e-9)
print('S1/S2/S3 PASS: all 15 comparison rows, fresh-only reconstruction and 18 profile proportions')
for n in ['1','2','3','4','5','s1','s2','s3','s4']:
 p=D/f'fig_{n}.pdf'
 with Image.open(p.with_suffix('.png')) as i:
  assert abs(i.info['dpi'][0]-600)<.1 and abs(i.width/600*25.4-161.5)<.1
 assert len(list(ET.parse(p.with_suffix('.svg')).iter('{http://www.w3.org/2000/svg}text')))>0
 assert b'/FontFile2' in p.read_bytes()
 if shutil.which('pdffonts') and shutil.which('pdftotext'):
  fonts=subprocess.check_output(['pdffonts',str(p)]).decode().splitlines()[2:]
  assert all(re.search(r'yes\s+yes\s+yes',x) for x in fonts)
  txt=subprocess.check_output(['pdftotext',str(p),'-']).decode()
  assert re.search('[一-鿿]',txt) and '\ufffd' not in txt
  print(n,'embedded fonts and Chinese extraction PASS')
print('V3 FIGURES PASS')
