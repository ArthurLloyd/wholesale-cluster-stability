"""从 R8 运行记录生成论文图，输出到独立目录。无网络请求，不训练模型。"""
from pathlib import Path
import argparse
import pandas as pd
import numpy as np
import matplotlib as mpl
mpl.use('Agg')
from matplotlib import pyplot as plt
from matplotlib import font_manager

ink,blue,teal,rust,gray='#172635','#315E80','#10655D','#A33E12','#4F5962'
available={x.name for x in font_manager.fontManager.ttflist}
cn=next((n for n in ('Microsoft YaHei','Noto Sans CJK SC','SimHei','PingFang SC','WenQuanYi Micro Hei') if n in available),None)
if not cn: raise RuntimeError('请准备中文字体后重新绘图。')
mpl.rcParams.update({'font.family':['Arial' if 'Arial' in available else 'DejaVu Sans',cn,'DejaVu Sans'],
'font.size':10.3,'axes.spines.right':False,'axes.spines.top':False,'axes.linewidth':.65,
'axes.edgecolor':gray,'axes.titlecolor':ink,'axes.labelcolor':ink,'text.color':ink,
'xtick.color':ink,'ytick.color':ink,'xtick.major.size':2.6,'ytick.major.size':2.6,
'axes.unicode_minus':False,'axes.axisbelow':True,'savefig.facecolor':'white'})
def finish(fig,d,i):
    fig.savefig(d/f'图{i}.png',dpi=380)
    plt.close(fig)

def starts(d,control):
    t=pd.read_csv(control/'配对明细.csv')
    assert t.shape[0]==100
    fig,axes=plt.subplots(1,3,figsize=(7.45,2.56),sharey=True)
    titles=['固定客户，单次启动','固定客户，十次择优','重抽客户，十次择优']
    for i,(ax,col) in enumerate(zip(axes,['单次J','十次J','重抽十次J'])):
        y=np.sort(t[col].to_numpy())
        x=np.arange(1,101)
        low=y<.65
        assert low.sum()==[34,0,22][i]
        ax.axhline(.65,color=rust,lw=1,ls=(0,(4,2)))
        ax.axhline(.80,color=blue,lw=1,ls=(0,(1,2)))
        ax.plot(x,y,lw=1.1,c=teal)
        ax.plot(x[low],y[low],linestyle='None',marker='o',ms=2.2,c=rust)
        ax.plot(x[~low],y[~low],linestyle='None',marker='.',ms=1.6,c=teal)
        ax.set(xticks=[1,25,50,75,100],ylim=(-.02,1.04),xlim=(0,102))
        ax.set_yticks([0,.25,.50,.65,.80,1],['0','0.25','0.50','0.65','0.80','1.00'])
        ax.tick_params(labelsize=9.4)
        ax.grid(axis='x',lw=.45,color='#DFE4E5')
        ax.set_title(titles[i],fontsize=10.6,pad=7)
        ax.text(.98,.105,f'低于 0.65 的有 {low.sum()} 轮',ha='right',transform=ax.transAxes,fontsize=9.7)
    axes[0].set_ylabel('第 1 群重合度 J',labelpad=5)
    fig.supxlabel('组内位次（按重合度从低到高排列）',y=.025,fontsize=10)
    fig.subplots_adjust(left=.10,right=.976,bottom=.245,top=.825,wspace=.16)
    finish(fig,d,1)

def ablation(d,main):
    data=pd.read_csv(main/'逐轮结果.csv')
    features=['生鲜','牛奶','杂货','冷冻','清洁纸品','熟食']
    fig,axes=plt.subplots(1,2,figsize=(7.45,3.04))
    for i,ax in enumerate(axes):
        fields=['完整',*features] if i==0 else features
        vals=[data.loc[data.scenario==n,'drop' if i else 'jaccard'].values for n in fields]
        assert all(len(v)==100 and np.isfinite(v).all() for v in vals)
        bp=ax.boxplot(vals,orientation='horizontal',patch_artist=True,widths=.54,whis=(10,90),showfliers=True,
               medianprops=dict(color=ink,linewidth=1.6),boxprops=dict(edgecolor=ink,linewidth=.8),
               capprops=dict(color=ink,linewidth=.85),whiskerprops=dict(color=gray,linewidth=.85),
               flierprops=dict(markersize=2.3,markeredgewidth=.6,markeredgecolor=gray,markerfacecolor='none'))
        for b in bp['boxes']:b.set_facecolor('#CEE3E1' if i==0 else '#F4DABE')
        ax.set_yticks(np.arange(1,len(fields)+1),['六项齐全' if n=='完整' else '删'+n for n in fields])
        ax.invert_yaxis()
        ax.tick_params(axis='y',length=0,labelsize=10)
        ax.tick_params(axis='x',labelsize=9.6)
        ax.set_title(('第 1 群的重合度 J','同轮降幅（完整 J 减删列 J）')[i],fontsize=10.8,pad=7)
        ax.grid(axis='x',lw=.5,color='#D8DEE1')
    axes[0].axvline(.65,color=rust,lw=1,ls=(0,(4,2)),zorder=0)
    axes[0].set(xlim=(-.025,1.03),xticks=np.arange(0,1.01,.2))
    axes[1].axvline(0,color=gray,lw=.8,zorder=0)
    axes[1].axvline(.20,color=rust,ls=(0,(4,2)),lw=1,zorder=0)
    axes[1].set(xlim=(-1,1),xticks=np.arange(-1,1.01,.5))
    fig.subplots_adjust(left=.126,right=.968,bottom=.135,top=.855,wspace=.425)
    finish(fig,d,2)

def high(d,profile):
    t=pd.read_csv(profile/'各群年度支出对照.csv')
    fig,axes=plt.subplots(1,3,figsize=(7.45,2.68),sharey=True)
    for ax,(k,g) in zip(axes,t.groupby('群'),strict=True):
        z=g.高于/g.客户数
        assert np.allclose(z,g.高于占比)
        y=np.arange(6)
        ax.barh(y,z,height=.48,color=teal if k==1 else blue,zorder=2)
        ax.axvline(.5,lw=1,color=rust,ls=(0,(4,2)),zorder=3)
        ax.barh(y,np.ones(6),height=.48,color='#EDF0F1',zorder=1)
        for a,b in zip(y,z):ax.text(1.415,a,f'{b:.1%}',va='center',ha='right',fontsize=9.8)
        ax.set_title(f'第 {k} 群（{g.客户数.iloc[0]} 家）',fontsize=10.5,pad=5)
        ax.set_yticks(y,g.品类)
        ax.set(ylim=(5.45,-.55),xlim=(-.01,1.45))
        ax.tick_params(axis='y',length=0,pad=6)
        ax.set_xticks([0,.5,1],['0','50%','100%'])
        ax.tick_params(axis='x',labelsize=9.3,length=0)
        ax.spines[:].set_visible(False)
    fig.subplots_adjust(left=.112,right=.993,bottom=.152,top=.84,wspace=.14)
    finish(fig,d,4)

if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('main',type=Path)
    ap.add_argument('control',type=Path)
    ap.add_argument('profile',type=Path)
    ap.add_argument('out',type=Path)
    opt=ap.parse_args()
    opt.out.mkdir(parents=True,exist_ok=False)
    starts(opt.out,opt.control)
    ablation(opt.out,opt.main)
    high(opt.out,opt.profile)
    print('FIGURES PASS',opt.out,cn)
