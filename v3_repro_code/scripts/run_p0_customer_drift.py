from study import *
boot=load(run/'bootstrap_rows.npy')
archive=read(run/'逐轮结果.csv').query("scenario=='完整'").sort_values('repeat')
members=read(run/'成员变动.csv')
L=np.stack([fit(raw,ix,3026+20*b)[0] for b,ix in enumerate(boot)])
assert L.shape==(100,440) and set(np.unique(L))=={1,2,3}
np.save(o/'base2026_labels_full',L)
def metrics(Y,k):
 a=ref==k-1;w=Y==k
 keep=(a&w).sum(1);lost=(a&~w).sum(1);add=(~a&w).sum(1)
 assert np.all(keep+lost==a.sum())
 return keep,lost,add,keep/(a.sum()+add)
err={}
for k in [1,2,3]:
 keep,lost,add,j=metrics(L,k)
 if k==1:
  for col,x in zip(['retained','removed','added'],[keep,lost,add]):assert np.array_equal(archive[col],x)
 old=archive[f'j{k}'].to_numpy()
 err[k]=float(abs(old-j).max())
 assert err[k]<=5.01e-8 and abs(np.char.mod('%.7f',j).astype(float)-old).max()<1e-9
assert (members.row==ids+1).all() and (members.original==ref+1).all()
assert abs((L==1).mean(0)-members['完整']).max()<1e-7
M=load(m/'multiseed_labels_full.npy')
idx=m/'multiseed_labels_index.json';inputs.append(idx)
index=json.loads(idx.read_text(encoding='utf8'))
assert index['axis0']==S and index['axis1']==list(range(1,101)) and index['axis2']==list(ids+1)
ms=read(m/'multiseed_rounds.csv').query("scenario=='完整'")
frames=[]
for s,Y in zip([2026]+S,[L,*M]):
 rows=boot if s==2026 else load(m/f'bootstrap_rows_s{s}.npy')
 if s!=2026:
  assert np.array_equal(rows,np.random.default_rng(s).integers(0,440,(100,440)))
  for k in [1,2,3]:assert abs(metrics(Y,k)[3]-ms.loc[ms.seed==s,f'j{k}']).max()<1e-9
 e=np.zeros_like(Y,bool);e[np.arange(100)[:,None],rows]=True
 n=e.sum(0);u=(~e).sum(0);assert (n+u==100).all()
 I=Y==1
 def rate(x,count):return np.divide((I&x).sum(0),count,out=np.full(440,np.nan),where=count>0)
 frames.append(pd.DataFrame(dict(row=ids+1,seed=s,n_inbag=n,n_oob=u,freq_all=I.mean(0),freq_inbag=rate(e,n),freq_oob=rate(~e,u))))
csv('customer_seed_frequencies',pd.concat(frames))
t=pd.DataFrame(dict(row=ids+1,original=ref+1))
for key in frames[0].columns[2:]:t['base_'+key]=frames[0][key]
for key in ['freq_all','freq_inbag','freq_oob']:
 mat=pd.concat([f[key] for f in frames[1:]],axis=1)
 for q,op in [('mean','mean'),('med','median'),('min','min'),('max','max')]:t['ms10_'+q+'_'+key]=getattr(mat,op)(axis=1)
 t['valid_seeds_'+key]=mat.count(axis=1)
def tier(x):return np.select([base&(x>=.9),base&(x>=.7),base,x>=.2,x>0],['高稳核心户','中稳过渡户','高频流失户','高频误入户','偶发误入户'],default='稳定群外户')
t['tier']=tier(t.base_freq_all);t['ms_tier']=tier(t.ms10_med_freq_all)
t['agree']=t.tier==t.ms_tier
t['gap']=t.base_freq_inbag-t.base_freq_oob
t=pd.concat([t,df],axis=1)
csv('customer_stability_440',t)
rho=[]
for mask in [base,ids>=0]:
 x=t.base_freq_all[mask]
 vals=[spearmanr(x,f.freq_all[mask]).statistic for f in frames[1:]]
 rho.append(dict(n=len(x),**{f's{s}':v for s,v in zip(S,vals)},minimum=min(vals),median=np.median(vals),maximum=max(vals),rho_mean=spearmanr(x,t.ms10_mean_freq_all[mask]).statistic,agree=t.agree[mask].mean()))
csv('customer_spearman_summary',rho)
groups=[];effects=[]
for (k,g),d in t.groupby(['original','tier']):
 for col in ['base_freq_all','base_freq_inbag','base_freq_oob','gap',*df.columns[2:]]:
  q=d[col].quantile([.25,.5,.75])
  groups.append([k,g,len(d),col,*q,d.agree.mean()])
csv('tier_profile_summary',pd.DataFrame(groups,columns='original tier n variable p25 median p75 agreement'.split()))
csv('posthoc_only',t.groupby(['original','tier',*df.columns[:2]]).size().reset_index(name='n'))
for left,right in [('高稳核心户','高频流失户'),('高稳核心户','非核心户'),('高频误入户','稳定群外户')]:
 x=t[t.tier==left];y=t[(base&(t.tier!=left)) if right=='非核心户' else t.tier==right]
 for col in df.columns[2:]:
  d=np.subtract.outer(x[col].to_numpy(float),y[col].to_numpy(float))
  ok=min(len(x),len(y))>=5
  effects.append([left,right,col,len(x),len(y),*x[col].quantile([.25,.5,.75]),*y[col].quantile([.25,.5,.75]),np.median(d) if ok else np.nan,np.sign(d).mean() if ok else np.nan,'descriptive' if ok else 'n<5: see customer_stability_440.csv'])
csv('tier_effect_sizes',pd.DataFrame(effects,columns='left right feature nx ny x25 x50 x75 y25 y50 y75 HL cliff_delta note'.split()))
keep,lost,add,j=metrics(L,1)
src=[]
for b in np.flatnonzero((j<.65)|(np.arange(len(j))==17)):
 counts=[int(((ref==k)&(L[b]==1)).sum()) for k in [1,2]]
 assert sum(counts)==add[b]
 src.append([b+1,j[b],j[b]<.65,keep[b],add[b],*counts,*[x/add[b] if add[b] else np.nan for x in counts]])
assert (j<.65).sum()==(archive.j1<.65).sum()
csv('drift_expansion_source',pd.DataFrame(src,columns='repeat j1 low retained added from2 from3 share2 share3'.split()))
finish('customer_drift',seeds=[2026]+S,max_raw_error=err,comparison='%.7f like audit.py, then abs error <1e-9; raw <=5.01e-8',unit='同一440家数据上的探索性个体画像，不作外总体显著性、因果关系、真实复购率或库存损失推断。Channel与Region未参与拟合。')
