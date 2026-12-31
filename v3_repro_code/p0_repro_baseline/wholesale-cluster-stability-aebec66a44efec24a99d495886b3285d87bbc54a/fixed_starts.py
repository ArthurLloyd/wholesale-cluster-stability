"""R8 补充对照。固定客户及六列，只把每轮一次启动改成十次选最小 WSS。"""
from pathlib import Path
import json,sys,datetime,argparse,itertools
import numpy as np
import pandas as pd
from scipy.spatial.distance import cdist
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import adjusted_rand_score
from audit import ROOT,K,B,STARTS,SEED,match
from core import lloyd
from verify_r8 import verify,same,sha,pair_ari

def run(d):
    d=Path(d).resolve()
    meta,raw,main,profiles,_=verify(d)
    assert B==100 and STARTS==10 and K==3 and SEED==2026
    x=StandardScaler().fit_transform(np.log1p(pd.read_csv(ROOT/'wholesale.zip').values[:,2:].astype(float)))
    ref=pd.read_csv(d/'参考成员.csv').cluster.to_numpy()-1
    target=meta['focus']-1; base=ref==target; size=base.sum()
    init=raw[raw.scenario=='仅换初始化'].set_index('repeat')
    boot=raw[raw.scenario=='完整'].set_index('repeat')
    detail=[]; seeds=[]
    for b in range(B):
        n=b+1; seed=SEED+1000+20*b
        # 十次择优包含一次启动的解。WSS 相同时取最早达到最小值的种子。
        fitted=[lloyd(x,K,seed+j) for j in range(STARTS)]
        wss=[v[1][-1] for v in fitted]; best=int(np.argmin(wss))
        seeds.append([n,seed,*wss])
        rec={'轮次':n,'首个种子':seed,'入选种子':seed+best,'单次WSS':wss[0],'十次择优WSS':wss[best]}
        assert wss[best]<=wss[0]
        for label,j in [('单次',0),('十次',best)]:
            y=cdist(x,fitted[j][3]).argmin(1)
            aligned,v,m=match(ref,y)
            # 仅用 WSS 选解。J 和 ARI 均在选解之后计算，不参与优化。
            ari=adjusted_rand_score(ref,y)
            cross=np.bincount(ref*K+y,minlength=K*K).reshape(K,K)
            same(ari,pair_ari(cross))
            same(v.sum(),max(sum(m[i,p[i]] for i in range(K)) for p in itertools.permutations(range(K))))
            belongs=aligned==target
            kept=int((base&belongs).sum());added=int((~base&belongs).sum())
            same(v[target],kept/(size+added))
            if j==0:
                same([ari,*v],[init.at[n,'ari'],*[init.at[n,f'j{k}'] for k in range(1,K+1)]])
            rec.update({label+'ARI':ari,label+'J':v[target],label+'保留':kept,label+'流失':size-kept,label+'新增':added})
        rec['重抽十次J']=boot.at[n,'jaccard']
        rec['启动差']=rec['十次J']-rec['单次J']
        rec['抽样差']=rec['重抽十次J']-rec['十次J']
        detail.append(rec)
    df=pd.DataFrame(detail); summary=[]
    for group,ari,j in [('固定客户·单次',df['单次ARI'],df['单次J']),('固定客户·十次择优',df['十次ARI'],df['十次J']),('重抽客户·十次择优',boot.ari,boot.jaccard)]:
        summary.append([group,len(j),ari.median(),j.median(),j.quantile(.10),j.quantile(.90),int((j<.65).sum())])
    tab=pd.DataFrame(summary,columns=['条件','轮数','ARI中位','J中位','J_P10','J_P90','J低于0.65轮数'])
    out=d/('等次数对照_'+datetime.datetime.now().strftime('%Y%m%d_%H%M%S'))
    out.mkdir()
    for name,frame in [('三组核对',tab),('配对明细',df),('各启动WSS',pd.DataFrame(seeds,columns=['轮次','首个种子']+['WSS_'+str(i+1) for i in range(STARTS)]))]:
        frame.to_csv(out/(name+'.csv'),index=False,encoding='utf-8-sig',float_format='%.10f')
    info={'source':d.name,'source_run':sha(d/'run.json'),'source_rows':sha(d/'逐轮结果.csv'),'script':sha(Path(__file__)),
          'starts':STARTS,'B':B,'seed':SEED,'rows_verified':len(df),'first_seed_matches':True,
          'output':{f.name:sha(f) for f in out.glob('*.csv')}}
    (out/'manifest.json').write_text(json.dumps(info,indent=2,ensure_ascii=False),encoding='utf8')
    print(tab.to_string(index=False));print('PASS',out,flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('directory',nargs='?');a=p.parse_args()
    if a.directory:target=Path(a.directory)
    else:
        done=[f for f in ROOT.glob('复跑_*') if (f/'run.json').is_file()]
        if not done:raise SystemExit('请先完成主实验')
        target=max(done,key=lambda q:q.name)
    run(target)
