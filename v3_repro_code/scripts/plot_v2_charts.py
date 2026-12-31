from study import *
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from PIL import Image
assert a.v2_root.resolve()==v
plt.rcParams.update({'font.family':['Arial','Microsoft YaHei'],'font.size':11,'axes.unicode_minus':False,'axes.spines.right':False,'axes.spines.top':False,'axes.spines.left':False,'axes.edgecolor':'#8B989B','text.color':'#193543','axes.labelcolor':'#193543','xtick.color':'#193543','ytick.color':'#193543'})
colors=['#196E70','#B65423','#47648E']
def save(f,name):
 f.savefig(o/(name+'.png'),dpi=600,facecolor='white')
 plt.close(f)
 with Image.open(o/(name+'.png')) as im:assert abs(im.info['dpi'][0]-600)<.1
def style(ax):
 ax.grid(axis='x',color='#dbe3e6',lw=.7);ax.set_axisbelow(True);ax.tick_params(axis='y',length=0)
def unit(ax):
 ax.set_xlim(-.02,1.025);ax.set_xticks(np.arange(0,1.01,.2))
 ax.axvline(.65,color='#71797D',ls='--',lw=1)
c=read(v/'p0_multiseed/multiseed_cluster_summary.csv')
p=read(v/'p1_perturbations/perturb_compare_with_boot.csv')
t=read(v/'p0_customer_drift/customer_stability_440.csv')
d=read(v/'p0_customer_drift/drift_expansion_source.csv').query('low')
f,axes=plt.subplots(1,2,figsize=(9,3.6))
f.subplots_adjust(left=.09,right=.97,top=.83,bottom=.21,wspace=.3)
for ax,col,title in zip(axes,['j_p10','n_low'],['J 的第 10 百分位数','J 低于 0.65 的轮数（每组 100 轮）']):
 style(ax);ax.set_title(title,pad=10,fontsize=12)
 for k,g in c.groupby('cluster'):
  y=3-k;x=g[col].to_numpy()
  ax.scatter(x,y+np.linspace(-.24,.24,len(x)),s=23,color=colors[k-1])
  ax.plot(np.median(x),y,marker='D',ms=7,mec='white',color='#192D38')
 ax.set_yticks([2,1,0],['第 1 群','第 2 群','第 3 群']);ax.set_ylim(-.47,2.47)
unit(axes[0]);axes[1].set_xlim(-1,5*np.ceil((c.n_low.max()+1)/5))
f.text(.5,.045,'圆点为各种子的结果，菱形为 10 组中位数。左图虚线为 0.65。',ha='center',fontsize=10)
save(f,'fig_b1')
order=['Bootstrap-440','Subsample-278','Subsample-352','Jitter-sigma005','Jitter-sigma010']
f,axes=plt.subplots(1,3,figsize=(9.5,4.1))
f.subplots_adjust(left=.17,right=.98,top=.85,bottom=.25,wspace=.13)
for k,ax in enumerate(axes,1):
 style(ax);unit(ax);ax.set_title(f'第 {k} 群',fontsize=12,pad=9)
 ax.set_ylim(-.5,4.5)
 ax.set_yticks(range(5),['扰动 σ = 0.10','扰动 σ = 0.05','无放回 352','无放回 278','有放回 440'] if k==1 else ['']*5)
 for q in p[p.cluster==k].itertuples():
  y=4-order.index(q.mechanism)
  ax.plot([q.j_p10_min,q.j_p10_max],[y,y],lw=2,color=colors[k-1],marker='|')
  ax.plot(q.j_p10_median,y,'o',ms=6,color=colors[k-1])
  ax.plot(q.base_j_p10,y-.19,'D',ms=5,mfc='white',mec='#193543')
f.text(.5,.115,'J 的第 10 百分位数',ha='center')
f.text(.5,.035,'线段与实心点为 5 个新种子的范围及中位数，空心菱形单列基线种子 2026。虚线为 0.65。',ha='center',fontsize=10)
save(f,'fig_b2')
f,(ax,bx)=plt.subplots(1,2,figsize=(9.5,4.2))
f.subplots_adjust(left=.09,right=.98,top=.82,bottom=.23,wspace=.33)
g=t[t.original==1].sort_values(['base_freq_all','row'],ascending=[False,True])
for y in [.7,.9]:ax.axhline(y,ls='--',color='#879698',lw=.9)
for label,color in zip(['高稳核心户','中稳过渡户','高频流失户'],[colors[0],colors[2],colors[1]]):
 mask=(g.tier==label).to_numpy()
 ax.scatter(np.arange(1,len(g)+1)[mask],g.base_freq_all[mask],s=15,color=color,label=label[:2]+' '+str(mask.sum()))
ax.set(xlim=(0,len(g)+1),ylim=(0,1.04),xlabel='按入群频率降序排列的客户序号',ylabel='入群频率')
ax.set_title('原第 1 群的客户分层',fontsize=12,pad=10)
ax.legend(loc='upper center',bbox_to_anchor=(.5,-.25),frameon=False,ncol=3,fontsize=9,handletextpad=.2,columnspacing=.65)
x=np.arange(len(d))
bx.bar(x,d.from2,color=colors[1],label='来自原第 2 群')
bx.bar(x,d.from3,bottom=d.from2,color=colors[2],label='来自原第 3 群')
bx.set_xticks(x,d['repeat'],rotation=90,fontsize=8)
bx.set(xlabel='重抽轮次',ylabel='新增客户数')
bx.set_title('第 1 群低分轮次的新增来源',fontsize=12,pad=10)
bx.legend(loc='upper center',bbox_to_anchor=(.5,-.25),frameon=False,ncol=2,fontsize=9)
save(f,'fig_c1')
finish('figures',dpi=600,fonts=['Arial','Microsoft YaHei'])
