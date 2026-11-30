from pathlib import Path
import os,sys,json,logging,hashlib
ROOT=Path(__file__).resolve().parents[1]
os.environ.setdefault('MPLCONFIGDIR',str(ROOT/'results/logs/mpl_cache'))
# Optional local runtime dependency directories supplied via environment.
for d in os.environ.get('ENSO_DEP_PATH','').split(os.pathsep):
 if d:sys.path.insert(0,d)
import numpy as np,pandas as pd,xarray as xr,yaml
CONFIG=yaml.safe_load((ROOT/'config.yaml').read_text(encoding='utf-8'))
for d in ['data/raw/sst','data/raw/godas','data/processed','data/metadata','results/eof','results/features','results/models','results/predictions','results/metrics','results/figures','results/logs']:(ROOT/d).mkdir(parents=True,exist_ok=True)
logging.basicConfig(level=logging.INFO,format='%(asctime)s %(message)s',handlers=[logging.StreamHandler(),logging.FileHandler(ROOT/'results/logs/run.log',encoding='utf-8')])
log=logging.getLogger('enso')
def dump(path,obj):
 p=ROOT/path;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(obj,ensure_ascii=False,indent=2,default=str),encoding='utf-8')
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def write_nc(da,path):
 ds=da.to_dataset(name=da.name) if isinstance(da,xr.DataArray) else da
 ds.to_netcdf(ROOT/path,engine='netcdf4',encoding={k:{'zlib':True,'complevel':3} for k in ds.data_vars})
def read_fields():return {k:xr.open_dataarray(ROOT/f'data/processed/{k}.nc').load() for k in ['eq_sst','eq_taux','eq_d20','north','south','target']}
