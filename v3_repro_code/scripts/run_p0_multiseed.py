from study import *
def worker(s):
 rows=np.random.default_rng(s).integers(0,440,(100,440)).astype('int16')
 np.save(o/f'bootstrap_rows_s{s}',rows)
 labels=[];records=[]
 for b,ix in enumerate(rows):
  u=np.setdiff1d(ids,ix)
  for c,name in enumerate(['完整']+A.NAMES):
   y,j,M=fit(raw,ix,s*100000+20*b,cols if not c else np.delete(cols,c-1))
   if not c:labels.append(y);before=j[0]
   w=y==1
   records.append([s,b+1,name,A.adjusted_rand_score(ref,y),*j,A.jac(base[u],w[u]),before-j[0],sum(base&w),sum(base&~w),sum(~base&w),M[0].max()-j[0]])
 return labels,records
if __name__=='__main__':
 assert a.seeds==S and (a.rounds,a.starts)==(100,10)
 z=parallel(worker,S)
 L=np.array([x[0] for x in z])
 assert L.shape==(10,100,440) and L.dtype==np.int8 and set(np.unique(L))=={1,2,3}
 np.save(o/'multiseed_labels_full',L)
 js('multiseed_labels_index',dict(axis0=S,axis1=list(range(1,101)),axis2=list(range(1,441)),labels='1-based matched cluster; axis2 original data row without header'))
 t=pd.DataFrame([i for _,rs in z for i in rs],columns='seed repeat scenario ari j1 j2 j3 oob drop retained removed added match_cost'.split())
 assert np.allclose(t.j1,t.retained/(base.sum()+t.added)) and (t.retained+t.removed==base.sum()).all()
 cs=[];fs=[]
 for s,g in t.groupby('seed'):
  u=g[g.scenario=='完整'];j=u.j1.to_numpy()
  cs.extend(dict(seed=s,**d) for d in stats(u))
  med=g.groupby('scenario')['drop'].median().loc[A.NAMES]
  for name,d in med.items():
   x=g[g.scenario==name].j1.to_numpy()
   e=d-med.drop(name).median()
   fs.append(dict(seed=s,feature=name,d50=d,excess=e,flag=int(d>=A.DROP and e>=A.EXCESS),n_break_065=sum((j>=.65)&(x<.65)),n_recover_065=sum((j<.65)&(x>=.65))))
 assert (len(t),len(cs),len(fs))==(7000,30,60)
 for k,x in zip(['rounds','cluster_summary','sensitivity_summary'],[t,cs,fs]):csv('multiseed_'+k,x)
 finish('multiseed',seeds=S,start_rule='100000*s+20*b+j, b=0..99,j=0..9',rows='default_rng(s).integers(0,440,(100,440)) then int16')
