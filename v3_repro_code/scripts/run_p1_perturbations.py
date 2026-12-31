from study import *
seeds=[a.base_seed,*a.indep_seeds]
assert seeds==[2026,*S[:5]] and a.sub_sizes==[278,352] and a.jitter_sigmas==[.05,.1] and (a.rounds,a.starts)==(100,10)
names=['Subsample-278','Subsample-352','Jitter-sigma005','Jitter-sigma010']
def worker(s):
 records=[];labels=[];draws=[];zlist=[]
 for b in range(a.rounds):
  row=[];pair=[]
  for h,name in enumerate(names):
   mech=min(h+1,3)
   seed=s*100000+mech*10000+20*b
   draw=seed+15
   if h<2:
    ix=np.random.default_rng(draw).choice(440,a.sub_sizes[h],replace=False)
    assert len(np.unique(ix))==len(ix)
    pair.append(ix);x=raw
   else:
    if h==2:
     Z=np.random.default_rng(draw).standard_normal(X.shape);zlist.append(Z)
    sigma=a.jitter_sigmas[h-2]
    x=np.log1p(X*np.exp(sigma*Z-.5*sigma**2));ix=ids
   y,j,_=fit(x,ix,seed)
   row.append(y)
   rec=dict(seed=s,repeat=b+1,mechanism=name,draw_seed=draw,start0=seed,ari=A.adjusted_rand_score(ref,y),n_train=len(ix))
   u=np.setdiff1d(ids,ix)
   for k in range(3):
    t=ref==k;w=y==k+1
    keep=(t&w).sum();lost=(t&~w).sum();add=(~t&w).sum()
    assert keep+lost==t.sum() and abs(j[k]-keep/(t.sum()+add))<1e-9
    rec[f'j{k+1}']=j[k]
    for label,I in [('inbag',ix),('oob',u)]:rec[f'{label}_j{k+1}']=A.jac(t[I],w[I])
   records.append(rec)
  labels.append(row);draws.append(np.concatenate(pair))
 np.savez_compressed(o/f'evidence_s{s}.npz',labels=np.array(labels),rows=np.array(draws,dtype='int16'),Z=np.array(zlist))
 return records
if __name__=='__main__':
 t=pd.DataFrame([row for data in parallel(worker,seeds) for row in data])
 assert len(t)==2400 and not t.duplicated(['seed','repeat','mechanism']).any()
 assert (t.groupby(['seed','repeat']).start0.nunique()==3).all()
 assert (t[t.mechanism.str.startswith('Jitter')].groupby(['seed','repeat']).draw_seed.nunique()==1).all()
 csv('perturb_rounds',t)
 rows=[]
 for (s,name),g in t.groupby(['seed','mechanism']):
  for d in stats(g):
   k=d['cluster']
   rows.append(dict(seed=s,mechanism=name,**d,**{f'{x}_j50':g[f'{x}_j{k}'].dropna().median() if g[f'{x}_j{k}'].notna().any() else np.nan for x in ['inbag','oob']}))
 assert len(rows)==72
 csv('perturb_summary',rows)
 ms=read(m/'multiseed_cluster_summary.csv')
 for d in ms[ms.seed.isin(seeds)].to_dict('records'):rows.append(dict(mechanism='Bootstrap-440',**d))
 L=load(v/'p0_customer_drift/base2026_labels_full.npy')
 baseline=pd.DataFrame({f'j{k}':[A.jac(ref==k-1,y==k) for y in L] for k in [1,2,3]})
 baseline['ari']=[A.adjusted_rand_score(ref,y) for y in L]
 for d in stats(baseline):rows.append(dict(seed=2026,mechanism='Bootstrap-440',**d))
 allrows=pd.DataFrame(rows)
 csv('perturb_by_seed_with_boot',allrows)
 compare=[]
 for (name,k),g in allrows.groupby(['mechanism','cluster']):
  x=g[g.seed!=2026];b=g[g.seed==2026].iloc[0]
  assert len(x)==5 and len(g)==6
  q=dict(mechanism=name,cluster=k,base_pass=b.stable,pass_count=x.stable.sum(),n_seeds=len(x))
  for col in ['j50','j_p10','n_low','ari50']:
   q['base_'+col]=b[col]
   for f in ['min','median','max']:q[col+'_'+f]=getattr(x[col],f)()
  compare.append(q)
 csv('perturb_compare_with_boot',compare)
 finish('perturb',seed_order=seeds,mechanisms=names,draw_seeds={str(s):{str(h):[s*100000+h*10000+20*b+15 for b in range(100)] for h in [1,2,3]} for s in seeds},rule='default_rng(draw_seed), choice without replacement for mech 1,2; mech 3 shares standard_normal((440,6)) across both doses. starts = draw_seed-15+j for j=0..9. log1p(X*exp(sigma*Z-sigma**2/2)). NPZ labels axes repeat,mechanism,row; rows concatenated 278 then 352, zero-based.',sigmas=a.jitter_sigmas)
