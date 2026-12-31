"""Python figure source. Run with the locked R8 environment and Microsoft YaHei + Arial.
The workflow connects fixed reference -> controlled changes -> aligned membership -> decision.
Quantitative panels isolate initialization, ablation, list expansion and seed uncertainty.
Evidence is descriptive. No fitted trends, inferential intervals or pooling across seeds.
"""
import os,hashlib,json
from pathlib import Path
D=Path(__file__).resolve().parent
os.environ['MPLCONFIGDIR']=str(D/'fontcache')
import matplotlib as mpl
mpl.use('Agg')
from matplotlib import pyplot as plt,font_manager
from matplotlib.patches import Rectangle
import numpy as np,pandas as pd
from PIL import Image
for family in ('Arial','Microsoft YaHei'): font_manager.findfont(family,fallback_to_default=False)
ink='#193341';teal='#006D72';rust='#AD491C';blue='#486598';grey='#607581';grid='#DDE4E6'
colors=[teal,rust,blue]
mpl.rcParams.update({'font.family':['Arial','Microsoft YaHei'],'font.size':8,'axes.spines.right':False,'axes.spines.top':False,'axes.spines.left':False,'axes.edgecolor':grey,'axes.linewidth':.6,'text.color':ink,'axes.labelcolor':ink,'xtick.color':ink,'ytick.color':ink,'xtick.major.size':2,'ytick.major.size':0,'axes.unicode_minus':False,'pdf.fonttype':42,'svg.fonttype':'none','legend.frameon':False,'legend.fontsize':7.5,'axes.titlesize':8.5,'axes.titlepad':6,'lines.linewidth':1})
def data(n):return pd.read_csv(D/'data'/(n+'.csv'))
def canvas(h,n=1,w=161.5):
 return plt.subplots(1,n,figsize=(w/25.4,h/25.4),dpi=150)
def finish(f,key):
 f.canvas.draw()
 rr=f.canvas.get_renderer()
 for t in f.findobj(mpl.text.Text):
  if not t.get_visible() or not t.get_text().strip():continue
  box=t.get_window_extent(rr)
  if box.width>0 and (box.x0<-1 or box.x1>f.bbox.width+1 or box.y0<-1 or box.y1>f.bbox.height+1):print(key,'check',t.get_text())
 for ext in ('pdf','svg','png'):f.savefig(D/('fig_'+key+'.'+ext),dpi=600,facecolor='white')
 plt.close(f)
def style(ax,axis='x'):
 ax.grid(axis=axis,lw=.45,color=grid);ax.set_axisbelow(True)
def threshold(ax,x):ax.axvline(x,color=grey,ls='--',lw=.85,zorder=1)
def unit(ax):
 ax.set_xlim(-.01,1.02);ax.set_xticks(np.linspace(0,1,6))
def tag(ax,name):ax.text(-.01,1.075,name,transform=ax.transAxes,weight='bold',fontsize=9)
ref=data('参考成员');sizes=ref.cluster.value_counts().sort_index()
assert sizes.tolist()==[81,212,147]
f,a=canvas(40);a.axis('off');a.set_position([0,0,1,1]);a.set_xlim(0,161.5);a.set_ylim(0,40)
steps=[
 ('参考划分',[f'{len(ref)} 家 · 六类支出','对数变换与标准化','固定三群']),
 ('等预算对照',['固定与重抽客户','十次启动择优','另设单次启动']),
 ('稳健性复核',['10 组各 100 轮','无放回抽样','乘性支出扰动']),
 ('名单诊断',['删列与特征重建','逐户留存与流入','客户距离差探索']),
 ('逐群决策',['J 中位数 ≥ 0.80','且 P10 ≥ 0.65','未达标先核单'])]
w=28.5
for i,(title,lines) in enumerate(steps):
 x=1+32.75*i;col=rust if i==4 else teal
 a.add_patch(Rectangle((x,10),w,28.8,fc='#F0F5F5' if i!=4 else '#FAF1E9',ec='none'))
 a.plot([x,x+w],[38.8]*2,color=col,lw=1.25)
 a.text(x+w/2,33.7,title,ha='center',va='center',color=col,weight='bold',fontsize=8.5)
 for j,s in enumerate(lines):a.text(x+w/2,27-5.9*j,s,ha='center',va='center',fontsize=7.65)
 if i:a.annotate('',(x-.25,24),(x-4,24),arrowprops=dict(arrowstyle='-|>',color=grey,lw=.8,shrinkA=0,shrinkB=0))
a.text(80.75,4.8,'各轮按训练样本标准化，向全体客户分配标签并按簇匹配。评价整体 ARI 与逐群 J，不外推真实复购。',ha='center',va='center',fontsize=7.8)
finish(f,'1')
ctrl=data('配对明细');assert len(ctrl)==100
c=data('multiseed_cluster_summary')
f,(ax,bx)=canvas(63,2);f.subplots_adjust(left=.09,right=.972,bottom=.24,top=.81,wspace=.34)
style(ax,'y');ax.set_ylim(-.02,1.05);ax.set_xlim(-1,102)
for y,ls in [(.65,'--'),(.8,':')]:ax.axhline(y,color=grey,ls=ls,lw=.85)
for key,name,col,mk in zip(['单次J','十次J','重抽十次J'],['固定·1 启动','固定·10 启动','重抽·10 启动'],[blue,teal,rust],['s','o','^']):
 x=np.sort(ctrl[key]);pos=np.arange(1,len(x)+1)
 ax.plot(pos,x,color=col,lw=1.2,marker=mk,ms=3,markevery=9,label=name)
ax.set_xticks([1,25,50,75,100]);ax.set_yticks([0,.2,.4,.65,.8,1])
ax.set_title('第 1 群名单重合度（每组 100 轮）');tag(ax,'a')
ax.set_ylabel('Jaccard 相似度');ax.set_xlabel('组内升序位次',labelpad=1)
ax.legend(loc='lower center',bbox_to_anchor=(.28,-.016),bbox_transform=f.transFigure,ncol=3,handlelength=1.1,handletextpad=.35,columnspacing=.55)
style(bx);threshold(bx,.65)
for k,g in c.groupby('cluster'):
 y=3-k;x=g.sort_values('seed').j_p10.to_numpy()
 bx.scatter(x,y+np.linspace(-.29,.29,len(x)),s=14,color=colors[k-1],lw=.2,ec='white')
 bx.plot(np.median(x),y,marker='D',ms=5,mec='white',mew=.6,color=ink)
 bx.text(.88,y,f'{int(g.stable.sum())}/10',ha='center',va='center',fontsize=8.5,weight='bold')
bx.set_yticks([2,1,0],['第 1 群','第 2 群','第 3 群']);bx.set_ylim(-.5,2.57)
bx.set_xlim(.2,.95);bx.set_xticks([.2,.4,.6,.8]);bx.set_title('10 个新种子的低分位数与达标次数');tag(bx,'b')
bx.set_xlabel('每个种子的 J 第 10 百分位数',labelpad=1)
f.text(.785,.033,'圆点为各次审计，菱形为中位数',ha='center',fontsize=7.5)
finish(f,'2')
t=data('逐轮结果');features=t.scenario.unique()[1:7]
f,axes=canvas(65.9,2);f.subplots_adjust(left=.123,right=.982,wspace=.14,top=.84,bottom=.16)
for i,(ax,col,title,lim,th) in enumerate(zip(axes,['j1','drop'],['删列后的第 1 群重合度 J','同轮降幅（完整模型 J − 删列模型 J）'],[(-.02,1.025),(-1,1)],[.65,.2])):
 style(ax);threshold(ax,th);ax.set_xlim(*lim)
 if i:ax.axvline(0,lw=.7,color=ink)
 for k,key in enumerate(features):
  g=t[t.scenario==key];assert len(g)==100
  color=teal if i==0 else rust
  ax.boxplot(g[col],positions=[k],orientation='horizontal',patch_artist=True,widths=.52,whis=(10,90),boxprops=dict(fc='#D4E9E6' if i==0 else '#F7DDC9',ec=color,lw=.8),medianprops=dict(color=ink,lw=1.3),whiskerprops=dict(color=color,lw=.8),capprops=dict(color=color,lw=.8),flierprops=dict(marker='o',ms=2,mec='none',mfc=color,alpha=.45))
 ax.set_yticks(range(6),features if not i else ['']*6);ax.invert_yaxis()
 ax.set_title(title);tag(ax,'ab'[i])
finish(f,'3')
cl=data('全样本成员');assert len(cl)==len(ref)
f,a=canvas(41.8);a.axis('off');a.set_position([0,0,1,1]);a.set_xlim(0,161.5);a.set_ylim(0,42)
for x,s in [(22,'生鲜年支出范围'),(60,'原名单内（家）'),(107,'原名单外（家）'),(150,'重合度 J')]:a.text(x,37,s,ha='center',va='center',weight='bold')
a.plot([2,159],[33,33],color=grey,lw=.6)
a.plot([71,71],[1,32],color=grey,lw=.55)
for i,(_,g) in enumerate(sorted(cl.groupby('仅生鲜'),key=lambda z:z[1].生鲜.min())):
 y=27-10*i;inside=sum(g.参考群==1);outside=len(g)-inside
 a.text(22,y,f'{g.生鲜.min():,} – {g.生鲜.max():,}',va='center',ha='center')
 for count,sign,color in [(inside,-1,teal),(outside,1,rust)]:
  dx=sign*count*.26;a.barh(y,dx,left=71,height=4.5,color=color)
  a.text(71+dx+sign*1.6,y,str(count),va='center',ha='left' if sign==1 else 'right',color=color)
 a.text(150,y,f'{inside/(sizes[1]+outside):.3f}',ha='center',va='center')
finish(f,'s2')
q=data('各群年度支出对照');assert q.等于.sum()==0
f,axes=canvas(58.1,3);f.subplots_adjust(left=.123,right=.98,wspace=.16,top=.82,bottom=.15)
for k,ax in enumerate(axes,1):
 style(ax);threshold(ax,50);ax.set_xlim(0,116);ax.set_xticks([0,50,100],['0','50%','100%'])
 g=q[q.群==k].set_index('品类').loc[features];xx=g.高于占比.to_numpy()*100
 ax.set_title(f'第 {k} 群（{sizes[k]} 家）');tag(ax,'abc'[k-1])
 ax.set_yticks(range(6),features if k==1 else ['']*6);ax.set_ylim(5.6,-.6)
 for y,x in enumerate(xx):
  ax.plot([0,x],[y,y],color=colors[k-1],lw=1.2)
  ax.scatter(x,y,s=16,color=colors[k-1]);ax.text(x+4,y,f'{x:.0f}%',va='center',fontsize=7)
finish(f,'s3')

c=data('multiseed_cluster_summary')
p=data('perturb_compare_with_boot')
customers=data('customer_stability_440')
d=data('drift_expansion_source').query('low')
assert len(c)==30 and len(p)==15 and len(d)==22
f,axes=canvas(63,2,161.5);f.subplots_adjust(left=.092,right=.98,bottom=.19,top=.85,wspace=.29)
for i,(ax,col,title) in enumerate(zip(axes,['j_p10','n_low'],['J 的第 10 百分位数','低于 0.65 的轮数（每组 100 轮）'])):
 style(ax);ax.set_title(title);tag(ax,'ab'[i])
 for k,g in c.groupby('cluster'):
  y=3-k;x=g.sort_values('seed')[col].to_numpy()
  ax.scatter(x,y+np.linspace(-.25,.25,len(x)),s=13,color=colors[k-1],lw=0)
  ax.plot(np.median(x),y,marker='D',ms=5,mec='white',mew=.6,color='#172329')
 ax.set_yticks([2,1,0],['第 1 群','第 2 群','第 3 群']);ax.set_ylim(-.45,2.45)
unit(axes[0]);threshold(axes[0],.65);axes[1].set_xlim(-.4,5*np.ceil((c.n_low.max()+1)/5))
finish(f,'s4')
order=['Bootstrap-440','Subsample-278','Subsample-352','Jitter-sigma005','Jitter-sigma010']
f,axes=canvas(68,3,161.5);f.subplots_adjust(left=.194,right=.98,top=.83,bottom=.21,wspace=.21)
for k,ax in enumerate(axes,1):
 style(ax);threshold(ax,.65);ax.set_xlim(.20,1.025);ax.set_xticks([.25,.5,.75,1])
 ax.set_title(f'第 {k} 群');tag(ax,'abc'[k-1]);ax.set_ylim(-.48,4.48)
 ax.set_yticks(range(5),['扰动 σ = 0.10','扰动 σ = 0.05','无放回 352','无放回 278','有放回 440'] if k==1 else ['']*5)
 for q in p[p.cluster==k].itertuples():
  y=4-order.index(q.mechanism)
  ax.plot([q.j_p10_min,q.j_p10_max],[y,y],lw=1.15,color=colors[k-1],marker='|',ms=4)
  ax.plot(q.j_p10_median,y,'o',ms=4,color=colors[k-1])
  ax.plot(q.base_j_p10,y-.22,'D',ms=3.5,mfc='white',mec=ink,mew=.8)
f.text(.58,.032,'J 的第 10 百分位数',ha='center')
finish(f,'s1')
f=plt.figure(figsize=(161.5/25.4,69/25.4),dpi=150)
ax=f.add_axes([.086,.244,.325,.59])
g=customers[customers.original==1].sort_values(['base_freq_all','row'],ascending=[False,True])
for y in [.7,.9]:ax.axhline(y,ls='--',color=grey,lw=.75)
for label,nm,color,yy in zip(['高稳核心户','中稳过渡户','高频流失户'],['核心','过渡','流失'],[teal,blue,rust],[.59,.4,.21]):
 mask=(g.tier==label).to_numpy()
 ax.scatter(np.arange(1,len(g)+1)[mask],g.base_freq_all[mask],s=9,color=color,lw=0)
 ax.text(.09,yy,f'{nm}  {mask.sum()} 家',color=color,transform=ax.transAxes)
ax.set(xlim=(0,len(g)+1),ylim=(0,1.04),xlabel='按留存频率降序排列的客户序号',ylabel='留存频率')
ax.set_title('原第 1 群的 81 家客户',pad=8);tag(ax,'a')
d=d.sort_values(['added','repeat'],ascending=[False,True])
for j in range(2):
 bx=f.add_axes([.504+j*.264,.244,.207,.59])
 part=d.iloc[11*j:11*(j+1)];x=np.arange(len(part))
 bx.barh(x,part.from2,color=rust,height=.68)
 bx.barh(x,part.from3,left=part.from2,color=blue,height=.68)
 bx.set_yticks(x,part['repeat'],fontsize=7.5);bx.set_ylim(10.6,-.6);bx.set_xlim(0,106);bx.set_xticks([0,50,100])
 style(bx)
f.text(.49,.88,'b',weight='bold',fontsize=9)
f.text(.738,.88,'22 个低分轮次的新增客户（按总数排序）',ha='center',fontsize=8.5)
f.text(.451,.543,'轮次',rotation=90,ha='center',va='center',fontsize=8)
f.text(.74,.108,'每轮新增客户数（家）',ha='center',fontsize=8)
for k,x,col in [(2,.226,rust),(3,.735,blue)]:
 total=d[f'from{k}'].sum()
 f.text(x,.022,f'■  原第 {k} 群贡献 {total:,} 户次（{total/d.added.sum():.1%}）',ha='center',color=col,fontsize=8)
finish(f,'4')
u=pd.read_csv(D/'geometry_rows.csv');rhos=pd.read_csv(D/'geometry_summary.csv')
f,axes=canvas(60,3)
f.subplots_adjust(left=.083,right=.988,top=.815,bottom=.218,wspace=.25)
for i,(label,key,title) in enumerate([('1','gap','原第 1 群'),('2+3','gap','原群外'),('2+3','target_gap','原群外')]):
 ax=axes[i];style(ax,'y');tag(ax,'abc'[i])
 g=u[u.original==1] if not i else u[u.original!=1]
 rho=rhos.loc[(rhos.group==label)&(rhos.metric==key),'rho_base'].item()
 ax.set_title(f'{title}（n = {len(g)}）')
 for k,h in g.groupby('original'):
  ax.scatter(h[key],h.base_freq_all,s=10,alpha=.68,edgecolors='none',color=colors[k-1],marker=['o','o','^'][k-1])
 ax.set_xlabel('最近与次近距离差' if i<2 else '相对第 1 群的距离差')
 ax.set_ylim(-.035,1.06);ax.set_xlim(-.08,3.2 if i<2 else 3.8);ax.set_xticks([0,1,2,3])
 assert g[key].max()<ax.get_xlim()[1]
 if i==0:ax.set_ylabel('入第 1 群频率')
 ax.text(.95,.09 if not i else .87,f'ρ = {rho:.3f}',ha='right',transform=ax.transAxes,fontsize=8.5)
f.text(.54,.018,'原群外客户中，橙色圆点表示原第 2 群，蓝色三角表示原第 3 群。',fontsize=7.3,ha='center')
finish(f,'5')
