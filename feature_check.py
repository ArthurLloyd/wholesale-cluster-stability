"""R8 事后补充实验。使用原参考名单、种子、100 份抽样索引，比较单列与两列输入。"""
from itertools import permutations
from pathlib import Path
from datetime import datetime
import argparse
import json
import numpy as np
import pandas as pd
from sklearn.metrics import adjusted_rand_score
from audit import K, B, ROOT, SEED, STARTS, NAMES, fit_predict, match
from verify_r8 import verify, sha, pair_ari

SCENARIOS = {'六项齐全': list(range(6)), '仅生鲜': [0], '仅冷冻': [3],
             '生鲜与冷冻': [0,3], '仅牛奶': [1], '仅杂货': [2], '仅清洁纸品': [4], '仅熟食': [5]}
MAIN = list(SCENARIOS)[:4]

def score(ref, labels, focus):
    aligned, similarities, sim = match(ref, labels)
    cross = np.bincount(K * ref + labels, minlength=K*K).reshape(K,K)
    # 用六种对应关系及集合计数分别核查一一匹配和目标群得分。
    totals = [sum(sim[j,p[j]] for j in range(K)) for p in permutations(range(K))]
    np.testing.assert_allclose(max(totals), similarities.sum(), atol=1e-12)
    target = ref == focus
    found = aligned == focus
    kept = int((target & found).sum())
    added = int((~target & found).sum())
    lost = int((target & ~found).sum())
    j = kept / (kept + lost + added)
    ari = adjusted_rand_score(ref,labels)
    np.testing.assert_allclose([j,ari],[similarities[focus],pair_ari(cross)],atol=1e-12)
    record = dict(J=j, 最佳J=sim[focus].max(), 保留=kept, 移出=lost, 新增=added,
                  名单家数=kept+added, 保留率=kept/int(target.sum()), 原成员占比=kept/int(found.sum()),
                  ARI=ari, 匹配并列=sum(abs(s-max(totals))<1e-12 for s in totals))
    return record,aligned

def annual_groups(spend, labels, ref, focus):
    rows = []
    for i in sorted(set(labels),key=lambda t:spend[labels==t].min()):
        mask = labels==i
        target_count = int((mask & (ref==focus)).sum())
        rows.append([int(i+1),int(spend[mask].min()),int(spend[mask].max()),
                     int(mask.sum()),target_count,int(mask.sum())-target_count])
    return pd.DataFrame(rows,columns=['对齐群','最小值','最大值','家数','原81家','其余客户'])

def calculate(directory):
    meta,raw,*_ = verify(directory)
    ref = pd.read_csv(directory/'参考成员.csv').cluster.to_numpy()-1
    samples = np.load(directory/'bootstrap_rows.npy',allow_pickle=False)
    source = pd.read_csv(ROOT/'wholesale.zip')
    data = np.log1p(source.values[:,2:].astype(float))
    ids = np.arange(len(data))
    focus = meta['focus']-1
    assert meta['n']==81 and focus==0 and K==3 and B==100 and STARTS==10
    assert source.columns[2]=='Fresh' and source.columns[5]=='Frozen'
    baseline = raw[raw.scenario=='完整'].set_index('repeat')
    results = []
    by_client = pd.DataFrame({'原行号':ids+1,'参考群':ref+1,'生鲜':source.Fresh})
    for name,mask in SCENARIOS.items():
        for b,ix in enumerate([ids,*samples]):
            seed = SEED if b==0 else SEED+1000+20*(b-1)
            labels,_ = fit_predict(data,ix,mask,seed)
            stats,aligned = score(ref,labels,focus)
            if b==0:
                by_client[name] = aligned+1
            if name=='六项齐全':
                if b==0:
                    np.testing.assert_array_equal(aligned,ref)
                else:
                    np.testing.assert_allclose([stats['J'],stats['ARI'],stats['保留'],stats['新增']],
                                               baseline.loc[b,['jaccard','ari','retained','added']].to_numpy(float),
                                               atol=6e-8,rtol=0)
            results.append(dict(条件=name,轮次=b,首个种子=seed,**stats))
    full = pd.DataFrame(results)
    fixed = full[full.轮次==0].copy()
    boot = full[full.轮次>0].copy()
    wide = boot.pivot(index='轮次',columns='条件',values='J')
    boot['同轮完整J'] = boot.轮次.map(wide['六项齐全'])
    boot['配对降幅'] = boot.同轮完整J-boot.J
    boot['相对仅生鲜增量'] = boot.J-boot.轮次.map(wide['仅生鲜'])
    rows = []
    for label,g in boot.groupby('条件',sort=False):
        assert len(g)==B
        q = g.J.quantile
        rows.append(dict(条件=label,J中位=q(.5),P10=q(.1),P90=q(.9),最小J=g.J.min(),最大J=g.J.max(),
                         低于065=int((g.J<.65).sum()),单群最佳中位=g.最佳J.median(),
                         单群最佳峰值=g.最佳J.max(),匹配改善轮数=int((g.最佳J-g.J>1e-12).sum()),
                         保留中位=g.保留.median(),移出中位=g.移出.median(),新增中位=g.新增.median(),
                         ARI中位=g.ARI.median(),降幅中位=g.配对降幅.median(),
                         比仅生鲜高=int((g.相对仅生鲜增量>1e-12).sum()),
                         相对仅生鲜增量中位=g.相对仅生鲜增量.median()))
    composition=annual_groups(source.Fresh.to_numpy(),by_client['仅生鲜'].to_numpy()-1,ref,focus)
    return {'全样本对照':fixed,'逐轮对照':boot,'各条件汇总':pd.DataFrame(rows),
            '全样本成员':by_client,'生鲜三群构成':composition}

def fingerprints(directory):
    return {path.name:sha(path) for path in [Path(__file__),ROOT/'wholesale.zip',ROOT/'core.py',
            ROOT/'audit.py',directory/'run.json',directory/'bootstrap_rows.npy',
            directory/'参考成员.csv',directory/'逐轮结果.csv']}

def execute(directory,check=None):
    directory=directory.resolve()
    inputs=fingerprints(directory)
    if check:
        info=json.loads((check/'记录.json').read_text(encoding='utf8'))
        assert info['inputs']==inputs
        for name,checksum in info['files'].items():
            assert sha(check/name)==checksum
    frames=calculate(directory)
    if check:
        for name,frame in frames.items():
            actual=pd.read_csv(check/(name+'.csv'))
            pd.testing.assert_frame_equal(actual,frame.reset_index(drop=True),check_dtype=False,rtol=0,atol=6e-11)
        print('REPLAY PASS',check)
        return
    out=directory/('特征补充_'+datetime.now().strftime('%Y%m%d_%H%M%S_%f'))
    out.mkdir()
    for name,frame in frames.items():
        frame.to_csv(out/(name+'.csv'),index=False,float_format='%.10f',encoding='utf-8-sig')
    info={'source':directory.name,'inputs':inputs,'models':SCENARIOS,'starts':STARTS,
          'B':B,'seed':SEED,'description':'事后补充。全样本为第0轮，只汇总1至100轮。每次与同一六维参考群比较。',
          'files':{f.name:sha(f) for f in out.glob('*.csv')}}
    (out/'记录.json').write_text(json.dumps(info,indent=2,ensure_ascii=False),encoding='utf8')
    for key in ['全样本对照','各条件汇总','生鲜三群构成']:
        print(frames[key].round(5).to_string(index=False))
    print('PASS',out)

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('run',type=Path,nargs='?')
    parser.add_argument('--check',type=Path)
    args=parser.parse_args()
    selected=args.run or max((p for p in ROOT.glob('复跑_*') if (p/'run.json').is_file()),default=None)
    if selected is None:
        raise SystemExit('请指定主实验目录')
    execute(selected,args.check)

