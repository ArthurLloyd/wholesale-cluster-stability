"""复核年度支出交叉计数、袋外名单与匹配敏感性。输入来自原始表和主实验，不重训模型。"""
from pathlib import Path
from statistics import median
import argparse
import csv
import io
import zipfile
import numpy as np
import pandas as pd
from verify_r8 import verify, ROOT

def check(run):
    meta,raw,*_=verify(run)
    with zipfile.ZipFile(ROOT/'wholesale.zip') as z:
        data=list(csv.DictReader(io.StringIO(z.read(z.namelist()[0]).decode('utf-8-sig'))))
    labels=pd.read_csv(run/'参考成员.csv', index_col='row').cluster
    def column(name):
        return [int(row[name]) for row in data]
    fresh,frozen=column('Fresh'),column('Frozen')
    low_fresh,low_frozen=median(fresh),median(frozen)
    assert (low_fresh,low_frozen)==(8504,1526)
    assert low_fresh not in fresh and low_frozen not in frozen
    counts=np.zeros((3,2,2),dtype=int)
    for i,(x,y) in enumerate(zip(fresh,frozen,strict=True),1):
        counts[labels.at[i]-1,int(x<low_fresh),int(y<low_frozen)]+=1
    combined=counts.sum(axis=0)
    assert combined.tolist()==[[135,85],[85,135]]
    assert counts[:,1,1].tolist()==[70,43,22]
    assert counts[meta['focus']-1].sum()==81
    print('行按生鲜高、低，列按冷冻高、低排序')
    print('全体',combined,sep='\n')
    print('均低于中位数，分群计数',counts[:,1,1])
    for i in (45,200):
        print('数据行',i,'参考群',labels.at[i],data[i-1])
    assert [fresh[i-1] for i in (45,200)]==[9670,9670]
    assert [frozen[i-1] for i in (45,200)]==[541,520]
    assert [column('Grocery')[i-1] for i in (45,200)]==[10471,2112]
    assert labels.loc[[45,200]].tolist()==[1,2]
    fields=['Fresh','Milk','Grocery','Frozen','Detergents_Paper','Delicassen']
    amounts=np.asarray([column(f) for f in fields]).T
    assert amounts.shape==(440,6) and np.all(amounts>0)
    assert ((amounts==amounts.max(axis=1,keepdims=True)).sum(axis=1)==1).all()
    keep=labels.loc[range(1,441)].to_numpy()==1
    subset=amounts[keep]
    biggest=np.bincount(subset.argmax(axis=1),minlength=6)
    assert biggest.tolist()==[7,13,61,0,0,0]
    assert (2*subset[:,2]>subset.sum(axis=1)).sum()==18
    assert (subset[:,4]>median(column('Detergents_Paper'))).sum()==70
    assert (2*subset.max(axis=1)>subset.sum(axis=1)).sum()==23
    totals=subset.sum(axis=0)
    assert totals.tolist()==[232404,575055,1009177,49183,444473,63283]
    assert totals.sum()==2373575 and totals.argmax()==2
    print('第 1 群杂货金额占本群六类合计',f'{totals[2]}/{totals.sum()} = {totals[2]/totals.sum():.1%}')
    print('六类支出均为正数的商户',int((amounts>0).all(axis=1).sum()))
    print('第 1 群各类支出最高的家数（按原始列顺序）',biggest)
    print('第 1 群杂货支出过半的家数',int((2*subset[:,2]>subset.sum(axis=1)).sum()))
    sampled=np.load(run/'bootstrap_rows.npy',allow_pickle=False)
    unique=[len(set(ix)) for ix in sampled]
    assert (min(unique),median(unique),max(unique))==(264,277,291)
    base=raw[raw.scenario=='完整']
    assert base.oob.notna().sum()==100
    assert ((base.jaccard<.65)&(base.oob<.65)).sum()==21
    assert (base.oob<.65).sum()==21
    print('抽中不同客户数的最小值、中位数、最大值',min(unique),median(unique),max(unique))
    print('袋外 J 的 P10、中位数',base.oob.quantile([.1,.5]).to_list())
    r76=base.set_index('repeat').loc[76]
    assert r76.added==36 and r76.retained==72
    np.testing.assert_array_equal(r76[['ari','j2','j1']].astype(float).round(3),[.784,.950,.615])
    extra=raw[raw.scenario!='仅换初始化'].copy()
    extra['单群最佳']=extra.jaccard+extra.match_cost
    for method in ['jaccard','单群最佳']:
        mat=extra.pivot(index='repeat', columns='scenario', values=method)
        assert mat.shape==(100,7) and mat.notna().all().all()
        drop=mat.drop(columns='完整').rsub(mat.完整,axis=0).median()
        delta=drop.copy()
        for name in drop.index:
            delta[name]=drop[name]-drop.drop(name).median()
        assert set(drop[(drop>=.20)&(delta>=.10)].index)=={'生鲜','冷冻'}
        np.testing.assert_array_equal(drop[['生鲜','冷冻']].round(3),[.320,.262])
        print(method,'生鲜、冷冻的配对降幅中位数',drop[['生鲜','冷冻']].round(6).to_list())
    print('SPENDING AND OOB PASS')
if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('directory',type=Path)
    check(ap.parse_args().directory)

