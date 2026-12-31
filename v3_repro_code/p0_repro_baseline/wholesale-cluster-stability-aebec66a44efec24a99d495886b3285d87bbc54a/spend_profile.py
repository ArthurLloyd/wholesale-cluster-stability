"""R8 事后探索。按同一品类的全体中位数，比较三个参考群的年度支出分布。
不重新聚类，不改动主结果。离线读取原始数据及本人主实验的参考成员。
"""
from pathlib import Path
from datetime import datetime
import argparse, json
import numpy as np
import pandas as pd
from verify_r8 import ROOT, NAMES, sha, verify

def compute(d):
    meta, _, _, _, _ = verify(d)
    x = pd.read_csv(ROOT/'wholesale.zip').iloc[:,2:].copy()
    assert list(x)==['Fresh','Milk','Grocery','Frozen','Detergents_Paper','Delicassen']
    x.columns = NAMES
    ref = pd.read_csv(d/'参考成员.csv')
    assert np.array_equal(ref.row, np.arange(1, len(x)+1))
    labels = ref.cluster
    med = x.median()
    records = []
    for col in NAMES:
        for label in sorted(labels.unique()):
            values = x.loc[labels.eq(label),col]
            high = int((values > med[col]).sum())
            low = int((values < med[col]).sum())
            ties = int((values == med[col]).sum())
            assert high+low+ties == len(values)
            records.append([col,med[col],label,int(label==meta['focus']),len(values),
                            high,ties,low,high/len(values),low/len(values)])
    table = pd.DataFrame(records,columns=['品类','全体中位数','群','目标群','客户数',
                                         '高于','等于','低于','高于占比','低于占比'])
    # 用独立的排序与逐行计数核对。所有比例均以相应参考群的客户数为分母。
    for name, part in table.groupby('品类',sort=False):
        vals=sorted(x[name].tolist())
        cut=(vals[219]+vals[220])/2
        assert (part.全体中位数==cut).all() and part.客户数.sum()==len(vals)==440
        for row in part.itertuples():
            raw = [v for v,lbl in zip(x[name],labels,strict=True) if lbl==row.群]
            assert sum(v>cut for v in raw)==row.高于
            assert sum(v<cut for v in raw)==row.低于
            assert sum(v==cut for v in raw)==row.等于
    return table

def draw(table, fn):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    plt.rcParams.update({'font.family':['Microsoft YaHei','DejaVu Sans'],
                         'axes.unicode_minus':False,'font.size':11})
    fig, axes=plt.subplots(1,3,figsize=(10.8,3.7),sharey=True)
    for i,(ax,(label,g)) in enumerate(zip(axes,table.groupby('群'),strict=True)):
        n=int(g.客户数.iloc[0])
        shade='#09675F' if g.目标群.iloc[0] else '#597992'
        yy=np.arange(len(g))
        ax.barh(yy,np.ones(len(g)),height=.45,color='#EAF0F2')
        ax.barh(yy,g.高于占比,height=.45,color=shade)
        ax.plot([.5,.5],[-.4,5.4],color='#BF621F',lw=1.1,ls=(0,(3,2)))
        for j,v in enumerate(g.高于占比):
            ax.text(1.385,j,f'{v:.1%}',va='center',ha='right',color='#173B47',fontsize=11)
        ax.set_title(f'群 {label}  ·  {n} 家',fontweight='bold',fontsize=12,color=shade,pad=8)
        ax.set_yticks(yy, g.品类.tolist());ax.set_ylim(5.53,-.53);ax.set_xlim(-.01,1.405)
        ax.set_xticks([0,.5,1],['0','50%','100%'])
        ax.tick_params(length=0,pad=6,colors='#294B57')
        ax.tick_params(axis='x',labelsize=9.5)
        ax.spines[:].set_visible(False)
    fig.subplots_adjust(left=.113,right=.986,top=.875,bottom=.124,wspace=.1)
    fig.savefig(fn,dpi=260,bbox_inches='tight',pad_inches=.055,facecolor='white')
    plt.close(fig)

def check(d, folder):
    assert folder.parent.resolve()==d.resolve()
    meta=json.loads((folder/'记录.json').read_text(encoding='utf8'))
    for name,fp in [('source',d/'run.json'),('members',d/'参考成员.csv'),
                    ('script',Path(__file__)),('data',ROOT/'wholesale.zip')]:
        assert meta[name]==sha(fp),name
    for f in ('各群年度支出对照.csv','各群高于同品类中位数的比例.png'):
        assert sha(folder/f)==meta['files'][f],f
    actual=pd.read_csv(folder/'各群年度支出对照.csv')
    pd.testing.assert_frame_equal(actual,compute(d),check_dtype=False,rtol=0,atol=6e-10)
    print('Profile PASS',folder.name,'rows',len(actual))
    return actual

def main(d):
    table=compute(d)
    out=d/('品类核对_'+datetime.now().strftime('%Y%m%d_%H%M%S'))
    out.mkdir()
    table.to_csv(out/'各群年度支出对照.csv',index=False,float_format='%.9f',encoding='utf-8-sig')
    draw(table,out/'各群高于同品类中位数的比例.png')
    meta={'source':sha(d/'run.json'),'members':sha(d/'参考成员.csv'),'script':sha(Path(__file__)),
          'data':sha(ROOT/'wholesale.zip'),'files':{f.name:sha(f) for f in out.iterdir() if f.is_file()},
          'purpose':'观察主实验后增加的品类描述。按全体同品类年度支出的中位数作比较，高于为严格大于。'}
    (out/'记录.json').write_text(json.dumps(meta,indent=2,ensure_ascii=False),encoding='utf8')
    p=table.pivot(index='品类',columns='群',values='高于占比').reindex(NAMES)
    print('Share above the all-customer median for each category')
    print((p*100).round(1).to_string())
    check(d,out)
    print(out)

if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('run',type=Path,nargs='?');ap.add_argument('--check',type=Path)
    a=ap.parse_args()
    d=a.run or max((f for f in ROOT.glob('复跑_*') if (f/'run.json').is_file()),default=None)
    if d is None:raise SystemExit('没有找到主实验的 run.json')
    if a.check:check(d,a.check)
    else:main(d)

