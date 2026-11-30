from pathlib import Path
import sys,os,json,hashlib,logging
for directory in os.environ.get('ENSO_DEP_PATH','').split(os.pathsep):
    if directory:sys.path.insert(0,directory)
import numpy as np,pandas as pd,xarray as xr,joblib
ROOT=Path(__file__).resolve().parents[1]
os.environ.setdefault('MPLCONFIGDIR',str(ROOT/'logs/mpl_cache'))
WORKSPACE=ROOT.parent.parent
LEGACY=WORKSPACE/'work/ENSO_AI_Project'
PREVIOUS=ROOT.parent/'ENSO_Reanalysis'
TIMES=pd.date_range('1980-01-01','2024-12-01',freq='MS')
logging.basicConfig(level=logging.INFO,format='%(asctime)s %(message)s',handlers=[logging.StreamHandler(),logging.FileHandler(ROOT/'logs/run.log',encoding='utf-8')])
log=logging.getLogger('emi')
logging.getLogger('fontTools').setLevel(logging.WARNING)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def dump(rel,obj):
    p=ROOT/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(obj,ensure_ascii=False,indent=2,default=str),encoding='utf-8')
def plan():return json.loads((ROOT/'config/experiment_config.json').read_text(encoding='utf-8'))
def save_nc(ds,path):
    if isinstance(ds,xr.DataArray):ds=ds.to_dataset(name=ds.name)
    ds.to_netcdf(ROOT/path,encoding={k:{'zlib':True,'complevel':3} for k in ds.data_vars})
def corr(a,b,axis=0):
    a=a-np.mean(a,axis=axis,keepdims=True);b=b-np.mean(b,axis=axis,keepdims=True)
    n=(a*b).sum(axis=axis);d=np.sqrt((a*a).sum(axis=axis)*(b*b).sum(axis=axis))
    return np.divide(n,d,out=np.full_like(n,np.nan,dtype=float),where=d>1e-12)
def metrics(p,o):
    p=np.asarray(p);o=np.asarray(o);sp=p.std();so=o.std();cov=np.mean((p-p.mean())*(o-o.mean()))
    return dict(N=len(o),ACC=float(corr(p,o)),RMSE=float(np.sqrt(np.mean((p-o)**2))),MAE=float(np.mean(abs(p-o))),Bias=float(np.mean(p-o)),StdRatio=float(sp/so),PredStd=float(sp),ObsStd=float(so),Slope=float(cov/(so*so)),MaxError=float(p.max()-o.max()),MinError=float(p.min()-o.min()))
