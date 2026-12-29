"""按单列聚类的真实成员绘制三群构成。"""
from pathlib import Path
import argparse
import hashlib,json
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

def draw(folder, filename):
    source=folder/'全样本成员.csv'
    info=json.loads((folder/'记录.json').read_text(encoding='utf-8'))
    assert hashlib.sha256(source.read_bytes()).hexdigest()==info['files'][source.name]
    clients=pd.read_csv(source)
    assert len(clients)==440 and clients['原行号'].is_unique
    original=clients.参考群.eq(1)
    assert original.sum()==81
    rows=[]
    for group,part in clients.groupby('仅生鲜'):
        kept=part.参考群.eq(1).sum()
        rows.append([int(part.生鲜.min()),int(part.生鲜.max()),int(kept),int(len(part)-kept)])
    rows.sort()
    assert len(rows)==3
    plt.rcParams.update({'font.family':['Microsoft YaHei','DejaVu Sans'],'axes.unicode_minus':False})
    fig,ax=plt.subplots(figsize=(10,2.55))
    green='#05695F'
    blue='#627B98'
    ax.set_xlim(-174,344)
    ax.set_ylim(-.59,3.12)
    ax.axis('off')
    for x,title,col in [(-122,'生鲜支出范围','#26394b'),(-32,'原群内',green),(79,'原群外',blue),(278,'合计（家）','#26394b'),(330,'J','#26394b')]:
        ax.text(x,2.83,title,ha='center',va='center',color=col,fontsize=12.8,fontweight='bold')
    ax.axhline(2.46,color='#C8D3DC',lw=1)
    ax.plot([0,0],[-.37,2.37],color='#415B69',lw=.9)
    for y,(low,high,kept,extra) in zip([2,1,0],rows):
        ax.text(-122,y,f'{low:,} – {high:,}',ha='center',va='center',fontsize=12.5,color='#142F3B')
        ax.barh(y,-kept,height=.41,color=green)
        ax.barh(y,extra,height=.41,color=blue)
        ax.text(-kept-5,y,str(kept),ha='right',va='center',color=green,fontsize=13,fontweight='bold')
        ax.text(extra+5,y,str(extra),ha='left',va='center',color=blue,fontsize=13)
        ax.text(278,y,str(kept+extra),ha='center',va='center',fontsize=13)
        ax.text(330,y,f'{kept/(81+extra):.3f}',ha='center',va='center',fontsize=13)
    fig.subplots_adjust(left=.011,right=.984,bottom=.01,top=.98)
    fig.savefig(filename,dpi=300,bbox_inches='tight',pad_inches=.03)
    plt.close(fig)

if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('directory',type=Path)
    ap.add_argument('output',type=Path,nargs='?')
    args=ap.parse_args()
    draw(args.directory,args.output or args.directory/'仅生鲜三群构成.png')

