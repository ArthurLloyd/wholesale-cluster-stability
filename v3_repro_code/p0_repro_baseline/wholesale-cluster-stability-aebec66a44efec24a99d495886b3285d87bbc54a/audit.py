"""R8。运行 python audit.py，过程和统计输出分开保存。"""
from pathlib import Path
import hashlib,sys,datetime,json,platform
import numpy as np,pandas as pd
from scipy.optimize import linear_sum_assignment
from scipy.spatial.distance import cdist
from sklearn.metrics import adjusted_rand_score
from sklearn.preprocessing import StandardScaler
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from core import lloyd
ROOT=Path(__file__).resolve().parent
K,B,STARTS,SEED=3,100,10,2026
THRESHOLDS=[(.80,.65),(.75,.60),(.70,.55)]
DROP,EXCESS=.20,.10
NAMES=['生鲜','牛奶','杂货','冷冻','清洁纸品','熟食']
def fit_predict(raw,ix,mask,seed,starts=STARTS):
    # 变换只看当前 bootstrap 样本，预测时保留原始行次序与唯一客户身份。
    scaler=StandardScaler().fit(raw[ix][:,mask])
    x=scaler.transform(raw[:,mask])
    y,h,_,centers=min((lloyd(x[ix],K,seed+j) for j in range(starts)),key=lambda r:r[1][-1])
    return cdist(x,centers).argmin(1),h[-1]
def match(ref,y):
    # 行为原簇、列为新簇；最大总 Jaccard 一对一匹配，防止两簇认领同一组。
    count=np.zeros((K,K),int)
    np.add.at(count,(ref,y),1)
    union=count.sum(1)[:,None]+count.sum(0)[None,:]-count
    sim=count/np.maximum(union,1)
    old,new=linear_sum_assignment(-sim)
    mapping=np.empty(K,int);mapping[new]=old
    return mapping[y],sim[old,new],sim
def jac(a,b):
    return (a&b).sum()/(a|b).sum() if np.any(a|b) else np.nan
def main():
    data=ROOT/'wholesale.zip'
    assert hashlib.sha256(data.read_bytes()).hexdigest()=='647e6a61683ed23f48c7b04e1e2be78835eca8758b32267603fc42a1479dbfb8'
    df=pd.read_csv(data);assert df.shape==(440,8) and not df.isna().any().any()
    raw=np.log1p(df.values[:,2:].astype(float));ids=np.arange(len(df));cols=np.arange(6)
    label='调试输出' if '--check' in sys.argv else '复跑_'+datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
    dest=ROOT/label;dest.mkdir(exist_ok='--check' in sys.argv)
    def emit(name,t):
        pd.DataFrame(t).to_csv(dest/(name+'.csv'),encoding='utf-8-sig',index=False,float_format='%.7f')
    ref,wss=fit_predict(raw,ids,cols,SEED)
    counts=np.bincount(ref);focus=min(range(K),key=lambda j:(counts[j],min(ids[ref==j])))
    assert len(counts)==K and np.allclose(match(ref,(ref+1)%K)[1],1)
    emit('参考成员',dict(row=ids+1,cluster=ref+1))
    profiles=[]
    for j in range(K):
        values=df.loc[ref==j,df.columns[2:]]
        profiles.append({'群':j+1,'人数':counts[j],'目标':int(j==focus),**dict(zip(NAMES,values.median()))})
    emit('画像',profiles)
    rng=np.random.default_rng(SEED)
    boot=rng.integers(0,len(df),size=(B,len(df)))
    np.save(dest/'bootstrap_rows.npy',boot)
    runs=[];stay=np.zeros((7,len(df)));base=ref==focus
    for b,ix in enumerate(boot):
        oob=np.setdiff1d(ids,ix)
        for j,scenario in enumerate(['完整']+NAMES+['仅换初始化']):
            mask=cols if j in (0,7) else np.delete(cols,j-1)
            same=j==7
            lab,_=fit_predict(raw,ids if same else ix,mask,SEED+1000+20*b,1 if same else STARTS)
            aligned,v,matrix=match(ref,lab)
            belongs=aligned==focus
            if j==0:before=v[focus]
            if not same:stay[j]+=belongs
            runs.append(dict(repeat=b+1,scenario=scenario,ari=adjusted_rand_score(ref,lab),
                  jaccard=v[focus],j1=v[0],j2=v[1],j3=v[2],
                  oob=np.nan if same else jac(base[oob],belongs[oob]),
                  drop=np.nan if same else before-v[focus],retained=(base&belongs).sum(),
                  removed=(base&~belongs).sum(),added=(~base&belongs).sum(),
                  match_cost=matrix[focus].max()-v[focus]))
    emit('逐轮结果',runs);r=pd.DataFrame(runs)
    emit('成员变动',{'row':ids+1,'original':ref+1,**dict(zip(['完整']+NAMES,stay/B))})
    summary=r.groupby('scenario',sort=False).agg(ARI=('ari','median'),J50=('jaccard','median'),
        J10=('jaccard',lambda x:x.quantile(.10)),J90=('jaccard',lambda x:x.quantile(.90)),
        OOB=('oob','median'),D50=('drop','median'),D10=('drop',lambda x:x.quantile(.1)),
        D90=('drop',lambda x:x.quantile(.90)),p_drop=('drop',lambda x:(x>=DROP).mean() if x.notna().all() else np.nan))
    d=summary.loc[NAMES,'D50']
    for name in NAMES:
        excess=d[name]-d.drop(name).median()
        summary.loc[name,'excess']=excess
        summary.loc[name,'flag']=int(d[name]>=DROP and excess>=EXCESS)
    emit('主结果',summary.reset_index())
    # 对照匹配规则，独立取最大值允许多个参考群对应同一新簇。
    independent=r.jaccard+r.match_cost
    assert (independent<=1+1e-10).all() and (r.match_cost>=-1e-10).all()
    sensitivity=[]
    for name,g in r.groupby('scenario',sort=False):
        best=independent.loc[g.index]
        sensitivity.append(dict(scenario=name,changed=int((g.match_cost>1e-10).sum()),
            paired50=g.jaccard.median(),paired10=g.jaccard.quantile(.1),
            best50=best.median(),best10=best.quantile(.1),max_gap=g.match_cost.max()))
    emit('匹配复核',sensitivity)
    emit('完整分群稳定性',[{'cluster':i,'median':r[r.scenario=='完整']['j'+str(i)].median(),
              'p10':r[r.scenario=='完整']['j'+str(i)].quantile(.10)} for i in range(1,K+1)])
    emit('阈值核查',[dict(median_min=med,p10_min=tail,
        stable=int(summary.loc['完整','J50']>=med and summary.loc['完整','J10']>=tail),
        flagged='、'.join(n for n in NAMES if summary.loc[n,'flag']==1) or '无') for med,tail in THRESHOLDS])
    emit('反例候选',r.sort_values(['scenario','jaccard','repeat']).groupby('scenario').head(2))
    assert len(r)==B*8 and np.allclose(r.retained+r.removed,counts[focus])
    assert (r.jaccard-(r.retained/(counts[focus]+r.added))).abs().max()<1e-9
    plt.rcParams.update({'font.family':['Microsoft YaHei','DejaVu Sans'],'axes.unicode_minus':False,'font.size':10})
    fig,ax=plt.subplots(1,2,figsize=(10.5,4.25),layout='constrained')
    for i,(names,col) in enumerate([(['完整']+NAMES,'jaccard'),(NAMES,'drop')]):
        values=[r[r.scenario==k][col].to_numpy() for k in names]
        labels=[k if k=='完整' else '去掉'+k for k in names]
        p=ax[i].boxplot(values,orientation='horizontal',patch_artist=True,showfliers=True,whis=(10,90),
            medianprops={'color':'#193543','linewidth':1.7},flierprops={'markersize':2.6,'alpha':.6})
        for k,patch in enumerate(p['boxes']):patch.set_facecolor('#DCEAE9' if i==0 else '#F3DCC7')
        ax[i].set_yticks(np.arange(1,len(names)+1),labels);ax[i].invert_yaxis()
        ax[i].grid(axis='x',alpha=.24);ax[i].set_axisbelow(True)
        for side in ('top','right'):ax[i].spines[side].set_visible(False)
        ax[i].set_title(['目标群的成员重合度','同一轮中删列产生的降幅'][i])
        ax[i].set_xlabel(['Jaccard','完整模型 J − 删列模型 J'][i])
    ax[0].axvline(.80,color='#155B59',ls='--');ax[0].axvline(.65,color='#155B59',ls=':')
    ax[1].axvline(.20,color='#B65423',ls='--');ax[1].axvline(0,color='#809096',lw=.8)
    fig.savefig(dest/'成员稳定性与配对降幅.png',dpi=240)
    meta={'focus':int(focus)+1,'n':int(counts[focus]),'wss':wss,'B':B,'starts':STARTS,'seed':SEED,'python':platform.python_version(),'code_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    meta['files']={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in (data,ROOT/'core.py',dest/'bootstrap_rows.npy')}
    meta['versions']={s:__import__('importlib.metadata',fromlist=['version']).version(s)
                      for s in ('numpy','pandas','scipy','scikit-learn','matplotlib')}
    (dest/'run.json').write_text(json.dumps(meta,indent=2),encoding='utf8')
    print(dest,meta);print(summary.round(4).to_string())
if __name__=='__main__':main()
