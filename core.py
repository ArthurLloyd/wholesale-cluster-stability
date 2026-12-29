"""复用实验八的手写 Lloyd 迭代，支持首轮输出。"""
import numpy as np
from scipy.spatial.distance import cdist
SEED=2026
def lloyd(X,k,seed=SEED,plus=True,track=False):
    """空簇从当前最远的点补入。记录更新后的 WSS 与第一次分配。"""
    rng=np.random.default_rng(seed)
    if plus:
        loc=[rng.integers(len(X))]
        while len(loc)<k:
            sq=cdist(X,X[loc],'sqeuclidean').min(1)
            loc.append(rng.choice(len(X),p=sq/sq.sum())) # 概率与最近中心距离平方成正比
    else:loc=rng.choice(len(X),k,replace=False)
    C=X[loc].copy();initial=C.copy();history=[];last=None
    for i in range(300):
        dist=cdist(X,C,'sqeuclidean')
        labels=dist.argmin(1) # 分配
        new=np.array([X[labels==j].mean(0) if (labels==j).any() else X[dist.min(1).argmax()] for j in range(k)])
        history.append(np.square(X-new[labels]).sum()) # 更新后的目标函数
        if track and not i:
            from common import save
            save('first_state.json',dict(initial=initial,centres=new,labels=labels))
        shift=np.linalg.norm(C-new);C=new
        if shift<1e-4 or np.array_equal(labels,last):break
        last=labels.copy()
    assert (np.diff(history)<1e-6).all()
    return labels,history,initial,C
