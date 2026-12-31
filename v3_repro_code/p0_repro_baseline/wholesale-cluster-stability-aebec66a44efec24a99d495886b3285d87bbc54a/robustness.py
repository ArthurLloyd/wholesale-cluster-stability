"""R8 补充分析。只读取已有的逐轮记录，不训练新模型或修改原判据。
用法：python robustness.py 复跑目录 输出目录，或 python robustness.py 复跑目录 输出目录 --check
"""
from pathlib import Path
import argparse
import numpy as np
import pandas as pd
from math import floor
from statistics import median

def linear(v,p):
    # 独立按升序及相邻位次权重复核线性分位数
    s=sorted(v)
    t=(len(s)-1)*p
    l=floor(t)
    return s[l]+(t-l)*(s[l+1]-s[l])

def summarize(folder):
    raw=pd.read_csv(folder/'逐轮结果.csv')
    assert len(raw)==800 and not raw.duplicated(['scenario','repeat']).any()
    def part(k):
        out=raw[raw.scenario==k].set_index('repeat').sort_index()
        assert list(out.index)==list(range(1,101))
        np.testing.assert_allclose(out.j1,out.retained/(81+out.added),atol=5.1e-8,rtol=0)
        assert (out.retained+out.removed==81).all()
        return out
    x=part('完整')
    ctrl=pd.read_csv(next(folder.glob('等次数对照_*/配对明细.csv'))).set_index('轮次').sort_index()
    assert np.array_equal(ctrl.index,x.index)
    assert np.array_equal(ctrl.首个种子,3026+20*np.arange(100))
    np.testing.assert_allclose(ctrl.重抽十次J,x.j1,atol=1e-8,rtol=0)
    change=x.j1-ctrl.十次J
    np.testing.assert_allclose(change,ctrl.抽样差,atol=1.1e-10,rtol=0)
    # 两组各沿用同一轮的十个启动种子，但客户抽样会改变实际初始中心
    assert (change<0).sum()==99 and round(change.median(),3)==-.166
    assert list(ctrl.index[change>=0])==[26]
    # 与更强的单项对照逐轮比较，使用原始保留和新增家数重新计算，避免三位小数舍入干扰。
    feat=pd.read_csv(next(folder.glob('特征补充_*/逐轮对照.csv')))
    assert len(feat)==800 and not feat.duplicated(['轮次','条件']).any()
    assert np.all(feat.首个种子==3026+20*(feat.轮次-1))
    feat['复算J']=feat.保留/(81+feat.新增)
    np.testing.assert_allclose(feat.复算J,feat.J,rtol=0,atol=1e-8)
    w=feat.pivot(index='轮次',columns='条件',values='复算J')
    np.testing.assert_array_equal(w.六项齐全,x.retained/(81+x.added))
    gain=w.生鲜与冷冻-w.仅冷冻
    assert (sum(gain>0),sum(gain==0),sum(gain<0),round(median(gain),3))==(68,1,31,.013)
    assert sum(w.生鲜与冷冻>w.仅生鲜)==100 and round(median(w.生鲜与冷冻-w.仅生鲜),3)==.103
    print('表6 同轮比较，合用减仅冷冻',int(sum(gain>0)),int(sum(gain==0)),int(sum(gain<0)),round(median(gain),6))
    checks=[]
    details=[]
    for k in range(1,4):
        v=x['j'+str(k)].to_numpy()
        r={'群':k}
        for label,val in [('前50轮',v[:50]),('后50轮',v[50:]),('全部',v)]:
            a,b=np.quantile(val,[.1,.5],method='linear')
            np.testing.assert_allclose([a,b],[linear(val,.1),median(val)],atol=1e-12,rtol=0)
            r.update({label+'中位数':b,label+'P10':a,label+'低于0.65':sum(val<.65),label+'达标':int(b>=.8 and a>=.65)})
        # 每次略去一次重抽结果。不是删掉某家客户，也不把这些结果当独立样本。
        temp=[]
        for repeat in x.index:
            y=np.delete(v,repeat-1)
            a,b=np.quantile(y,[.1,.5],method='linear')
            np.testing.assert_allclose([a,b],[linear(y,.1),median(y)],atol=1e-12,rtol=0)
            row={'群':k,'略去轮次':repeat,'略去值':v[repeat-1],'P10':a,'中位数':b,'达标':int(b>=.8 and a>=.65)}
            details.append(row)
            temp.append(row)
        r.update({'最低P10':min(u['P10'] for u in temp),'最高P10':max(u['P10'] for u in temp),'删一轮后达标次数':sum(u['达标'] for u in temp)})
        checks.append(r)
    audit=pd.DataFrame(checks)
    assert audit.删一轮后达标次数.to_list()==[0,10,0]
    assert audit.前50轮达标.to_list()==[0,1,0] and audit.后50轮达标.sum()==0
    # 配对转换按同一轮的两种拟合结果判定，跨过单轮界线不等于整簇通过稳定性筛查。
    paired=[]
    ok=x.j1>=.65
    for k in ['生鲜','牛奶','杂货','冷冻','清洁纸品','熟食']:
        y=part(k)
        good=y.j1>=.65
        loss=(x[['j1','j2','j3']]-y[['j1','j2','j3']]).median()
        mat=pd.crosstab(ok,good).reindex(index=[False,True],columns=[False,True],fill_value=0)
        cnt=[sum(ok & good),sum(ok & ~good),sum(~ok & good),sum(~ok & ~good)]
        assert cnt==mat.to_numpy()[::-1,::-1].flatten().tolist() and sum(cnt)==100
        paired.append([k,*cnt,*loss])
    col=['删除项','两次均达线','跌破','回升','两次均低于线','第1群降幅','第2群降幅','第3群降幅']
    cross=pd.DataFrame(paired,columns=col)
    assert list(cross.跌破)==[71,9,8,62,2,28] and list(cross.回升)==[0,4,7,1,17,2]
    both=ok & (part('生鲜').j1<.65) & (part('冷冻').j1<.65)
    assert sum(both)==57
    # 原客户保留率只作描述，0.80 不是新增的聚类判据。
    low=~ok
    many=x.retained/81>=.8
    larger=x.added>x.retained
    assert (sum(low),sum(low&many),sum(low&larger),sum(low&many&larger))==(22,16,14,9)
    assert x[low].added.median()==86 and x[ok].added.median()==2
    compare=pd.DataFrame({'轮次':x.index,'固定十次J':ctrl.十次J,'重抽十次J':x.j1,'重抽减固定':change,
                          '保留':x.retained,'新增':x.added,'保留率':x.retained/81,'原成员占新簇比例':x.retained/(x.retained+x.added),
                          '低于0.65':low.astype(int),'保留至少八成':many.astype(int),'新增多于保留':larger.astype(int),
                          '删生鲜或删冷冻均跌破':both.astype(int)})
    drop=x.j1.quantile(.1)
    assert .386<drop<.388
    return {'轮次敏感性':audit,'逐轮略去复核':pd.DataFrame(details),'配对跨线':cross,'固定与重抽对照':compare}

if __name__=='__main__':
    ps=argparse.ArgumentParser(description=__doc__)
    ps.add_argument('source',type=Path)
    ps.add_argument('target',type=Path)
    ps.add_argument('--check',action='store_true')
    a=ps.parse_args()
    data=summarize(a.source)
    if not a.check: a.target.mkdir(parents=True,exist_ok=False)
    for name,t in data.items():
        fn=a.target/(name+'.csv')
        csv=t.to_csv(index=False,lineterminator='\n',float_format='%.8f').encode('utf-8-sig')
        if a.check: assert fn.read_bytes()==csv,fn
        else: fn.write_bytes(csv)
    print('POSTHOC CHECKS PASS', [(k,len(t)) for k,t in data.items()])
