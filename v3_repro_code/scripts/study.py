import sys,time,os,json,argparse,hashlib,platform,subprocess
from pathlib import Path
start=time.perf_counter()
v=Path(__file__).resolve().parents[1]
os.environ.update(OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1',OMP_NUM_THREADS='1',MPLCONFIGDIR=str(v/'p0_repro_baseline/mplcache'))
import numpy as np,pandas as pd
from joblib import Parallel,delayed
from scipy.stats import spearmanr
parser=argparse.ArgumentParser()
for key in ['repo','out','multiseed-dir','v2-root']:parser.add_argument('--'+key,type=Path)
for key in ['seeds','indep-seeds','sub-sizes','jitter-sigmas']:parser.add_argument('--'+key,nargs='+',type=float if key=='jitter-sigmas' else int)
for key in ['rounds','starts','base-seed']:parser.add_argument('--'+key,type=int)
argv=json.loads(os.environ.setdefault('R8_ARGS',json.dumps(sys.argv)))
a=parser.parse_args(argv[1:])
r=a.repo.resolve();o=a.out.resolve();o.mkdir(exist_ok=True)
m=a.multiseed_dir
sys.path.insert(0,str(r))
import audit as A
run=r/'复跑_20261228_204046'
inputs=[r/'core.py',r/'audit.py',r/'wholesale.zip',run/'参考成员.csv',Path(__file__),Path(argv[0]),v/'p0_repro_baseline/env_manifest.json']
def read(p):
 inputs.append(p)
 return pd.read_csv(p)
def load(p):
 inputs.append(p)
 return np.load(p)
def csv(name,x):
 pd.DataFrame(x).to_csv(o/(name+'.csv'),index=False,encoding='utf-8-sig')
def js(name,x):
 (o/(name+'.json')).write_text(json.dumps(x,ensure_ascii=False,indent=2),encoding='utf8')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def finish(name,**kw):
 import importlib.metadata as im
 elapsed=time.perf_counter()-start
 print('PASS',name,elapsed,flush=True)
 js(name+'_meta',dict(command=subprocess.list2cmdline(sys.orig_argv),cwd=os.getcwd(),python=sys.version,os=platform.platform(),packages={d.name:d.version for d in im.distributions()},elapsed_seconds=elapsed,inputs={str(p.resolve()):sha(p) for p in inputs},outputs={p.name:sha(p) for p in o.iterdir() if p.is_file() and p.name not in ['run.log',name+'_meta.json']},**kw))
df=pd.read_csv(r/'wholesale.zip')
X=df.iloc[:,2:].to_numpy(float);raw=np.log1p(X)
ref=pd.read_csv(run/'参考成员.csv').cluster.to_numpy()-1
ids=np.arange(len(ref));cols=np.arange(6);base=ref==0
assert np.bincount(ref).tolist()==[81,212,147] and X.shape==(440,6)
S=list(range(101,1011,101))
def fit(x,ix,seed,mask=cols):
 lab,_=A.fit_predict(x,ix,mask,seed,10)
 y,j,M=A.match(ref,lab)
 return (y+1).astype('int8'),j,M
def stats(g):
 assert len(g)==100
 for k in [1,2,3]:
  j=g[f'j{k}'];p,q=j.quantile([.1,.5])
  yield dict(cluster=k,j50=q,j_p10=p,j90=j.quantile(.9),n_low=(j<.65).sum(),stable=int(q>=.8 and p>=.65),stable060=int(q>=.75 and p>=.6),stable055=int(q>=.7 and p>=.55),ari50=g.ari.median())
def parallel(fn,seeds):return Parallel(n_jobs=min(5,os.cpu_count()),backend='loky',verbose=5)(delayed(fn)(s) for s in seeds)
