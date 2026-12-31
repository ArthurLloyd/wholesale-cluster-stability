"""R8 离线复核。读取命令行指定的运行结果，保持原文件不变。"""
from pathlib import Path
from itertools import permutations
import sys,json,hashlib,argparse
import numpy as np
import pandas as pd
from audit import ROOT,K,B,SEED,NAMES,STARTS,DROP,EXCESS,THRESHOLDS,fit_predict
ORDER=['完整',*NAMES,'仅换初始化']
def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
def same(a,b,eps=1.6e-7):
    np.testing.assert_allclose(a,b,atol=eps,rtol=0,equal_nan=True)
def pair_ari(m):
    # 从同群客户对数出发，独立核对 sklearn 的 ARI。
    pairs=lambda x:np.sum(x*(x-1)//2)
    a,b,s,t=map(pairs,(m.sum(0),m.sum(1),m,m.sum()))
    return (2*s*t-2*a*b)/((a+b)*t-2*a*b)
def replicate(df,ref,boots,r,stay,focus,meta):
    """同种子重建标签，枚举三群的六种对应方式，避免重复使用指派算法。"""
    raw=np.log1p(df.values[:,2:].astype(float))
    ids,cols=np.arange(len(df)),np.arange(len(NAMES))
    pred,wss=fit_predict(raw,ids,cols,SEED)
    same(wss,meta['wss']);same(ref,pred)
    got=np.zeros((len(df),7));err=[];ties=0
    for j,ix in enumerate(boots):
        unseen=~np.isin(ids,ix)
        for h,s in enumerate(ORDER):
            init=h==7
            mask=cols if h in (0,7) else np.delete(cols,h-1)
            y,_=fit_predict(raw,ids if init else ix,mask,SEED+1000+20*j,1 if init else STARTS)
            m=np.bincount(ref*K+y,minlength=K*K).reshape(K,K)
            u=m.sum(0)[None,:]+m.sum(1)[:,None]-m
            jac=m/np.maximum(1,u)
            options=[tuple(p) for p in permutations(range(K))]
            jacs=np.array([[jac[i,p[i]] for i in range(K)] for p in options])
            ranks=jacs.sum(1)
            best=np.where(np.abs(ranks-ranks.max())<1e-10)[0]
            ties+=int(len(best)>1)
            row=r.loc[(j+1,s)]
            candidates=[t for t in best if max(abs(jacs[t]-row[['j1','j2','j3']].to_numpy(dtype=float)))<1e-7]
            assert len(candidates)>0,(j+1,s,'未达到最大总交并比')
            p=options[candidates[0]]
            first=ref==focus;second=y==p[focus]
            if not init:got[:,h]+=second
            den=np.sum((first|second)&unseen)
            oob=np.sum(first&second&unseen)/den if not init and den else np.nan
            same([row.ari,row.oob,row.match_cost,row.retained,row.removed,row.added],
                 [pair_ari(m),oob,jac[focus].max()-jac[focus,p[focus]],np.sum(first&second),np.sum(first&~second),np.sum(second&~first)])
    same(got/B,stay[ORDER[:7]].to_numpy())
    return ties
def verify(path,full=False):
    d=Path(path).resolve()
    load=lambda name:pd.read_csv(d/(name+'.csv'),encoding='utf-8-sig')
    meta=json.loads((d/'run.json').read_bytes())
    assert (K,B,SEED,STARTS)==(3,meta['B'],meta['seed'],meta['starts'])
    assert meta['code_sha256']==sha(ROOT/'audit.py')
    for key,h in meta['files'].items():
        assert key in ('bootstrap_rows.npy','wholesale.zip','core.py')
        assert h==sha((d if key.endswith('npy') else ROOT)/key)
    df=pd.read_csv(ROOT/'wholesale.zip')
    assert df.shape==(440,8) and not df.isna().any().any() and (df.iloc[:,2:]>=0).all().all()
    boots=np.load(d/'bootstrap_rows.npy',allow_pickle=False)
    assert np.array_equal(boots,np.random.default_rng(SEED).integers(0,len(df),size=(B,len(df))))
    ref=load('参考成员');stay=load('成员变动');prof=load('画像')
    same(ref.row,np.arange(1,len(df)+1));same(ref.row,stay.row);same(ref.cluster,stay.original)
    label=ref.cluster.to_numpy()-1;counts=np.bincount(label)
    focus=min(range(K),key=lambda t:(counts[t],np.where(label==t)[0][0]))
    assert focus+1==meta['focus'] and counts[focus]==meta['n']
    same(prof['人数'],counts);same(prof['目标'],np.arange(K)==focus)
    for i in range(K):
        same(prof.loc[i,NAMES].to_numpy(float),df.iloc[label==i,2:].median().to_numpy())
    raw=load('逐轮结果');assert len(raw)==8*B
    r=raw.set_index(['repeat','scenario'],verify_integrity=True)
    assert set(r.index)=={(i,s) for i in range(1,B+1) for s in ORDER}
    same(r.jaccard,r[f'j{focus+1}']);same(r.retained+r.removed,counts[focus])
    same(r.jaccard,r.retained/(counts[focus]+r.added))
    main=load('主结果').set_index('scenario');mchecks=load('匹配复核').set_index('scenario')
    byj=r.jaccard.unstack('scenario');dv=byj.rsub(byj['完整'],axis=0)
    for s in ORDER:
        g=r.xs(s,level='scenario');m=main.loc[s];chk=mchecks.loc[s]
        same([m.ARI,m.J50,m.J10,m.J90],[g.ari.median(),g.jaccard.median(),g.jaccard.quantile(.1),g.jaccard.quantile(.9)])
        best=g.jaccard+g.match_cost
        same([chk.best50,chk.best10,chk.max_gap,chk.changed],[best.median(),best.quantile(.1),g.match_cost.max(),(g.match_cost>0).sum()])
        if s=='仅换初始化':
            assert g[['drop','oob']].isna().all().all();continue
        same(g['drop'],dv[s]);same(m.OOB,g.oob.median())
        same([m.D50,m.D10,m.D90],[dv[s].median(),dv[s].quantile(.1),dv[s].quantile(.9)])
        same((stay.loc[stay.original==focus+1,s]).sum(),g.retained.mean())
        same((stay.loc[stay.original!=focus+1,s]).sum(),g.added.mean())
        if s in NAMES:
            med=dv[NAMES].median()
            same(m.excess,med[s]-med.drop(s).median(),2.6e-7)
            assert m.flag==int(m.D50>=DROP and m.excess>=EXCESS)
    f=r.xs('完整',level='scenario')
    for _,row in load('完整分群稳定性').iterrows():
        v=f['j'+str(int(row.cluster))];same([row['median'],row.p10],[v.median(),v.quantile(.1)])
    for (_,row),(lo,tail) in zip(load('阈值核查').iterrows(),THRESHOLDS,strict=True):
        same([lo,tail],[row.median_min,row.p10_min])
        assert row.stable==int(f.jaccard.median()>=lo and f.jaccard.quantile(.1)>=tail)
    tied=replicate(df,label,boots,r,stay,focus,meta) if full else None
    print('PASS',d.name,'rows',len(df),'duplicate rows',int(df.duplicated().sum()),'members',counts.tolist())
    print('paired grid',B,'x',len(ORDER),'focus',focus+1,'equal optima checked',tied if full else 'quick mode')
    return meta,raw,main,prof,stay
def check_control(directory,extra):
    """核对等次数补充对照与主实验的 100 组相同种子、首个解和 WSS 选择。"""
    d=Path(directory); e=Path(extra)
    info=json.loads((e/'manifest.json').read_text(encoding='utf8'))
    assert info['source_run']==sha(d/'run.json') and info['source_rows']==sha(d/'逐轮结果.csv')
    assert info['script']==sha(ROOT/'fixed_starts.py')
    for file,h in info['output'].items():assert sha(e/file)==h
    n=json.loads((d/'run.json').read_bytes())['n']
    main=pd.read_csv(d/'逐轮结果.csv')
    base=main[main.scenario=='完整'];once=main[main.scenario=='仅换初始化']
    df=pd.read_csv(e/'配对明细.csv'); w=pd.read_csv(e/'各启动WSS.csv');table=pd.read_csv(e/'三组核对.csv')
    assert len(df)==len(w)==B and len(table)==3
    same(df['轮次'],np.arange(1,B+1));same(df['轮次'],w['轮次']);same(df['首个种子'],w['首个种子'])
    same(df['首个种子'],np.arange(B)*20+SEED+1000)
    costs=w.iloc[:,2:].to_numpy();assert costs.shape==(B,STARTS)
    same(costs.min(axis=1),df['十次择优WSS']);same(costs[:,0],df['单次WSS'])
    ix=(df['入选种子']-df['首个种子']).to_numpy(int)
    assert np.all((ix>=0)&(ix<STARTS));same(costs[np.arange(B),ix],costs.min(axis=1))
    same(once.jaccard,df['单次J']);same(once.ari,df['单次ARI']);same(base.jaccard,df['重抽十次J'])
    same(df['启动差'],df['十次J']-df['单次J']);same(df['抽样差'],df['重抽十次J']-df['十次J'])
    for tag in ('单次','十次'):
        same(df[tag+'保留']+df[tag+'流失'],n)
        same(df[tag+'保留']/(n+df[tag+'新增']),df[tag+'J'])
    for i,(ari,v) in enumerate(((df['单次ARI'],df['单次J']),(df['十次ARI'],df['十次J']),(base.ari,base.jaccard))):
        same(table.iloc[i,1:].to_numpy(float),[B,ari.median(),v.median(),v.quantile(.1),v.quantile(.9),int((v<.65).sum())])
    print('Control PASS',e.name, 'matched rounds',B,'objective values',costs.size)
    return df,table

if __name__=='__main__':
    arg=argparse.ArgumentParser()
    arg.add_argument('directory');arg.add_argument('--full',action='store_true');arg.add_argument('--control')
    args=arg.parse_args();verify(args.directory,args.full)
    if args.control:check_control(args.directory,args.control)
