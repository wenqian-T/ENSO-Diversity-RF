from common import *
from transforms import EOFTransform,HsicSPCA
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import Ridge
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.model_selection import ParameterSampler
from functools import lru_cache
P=plan();GROUPS=P['groups']
OBS=pd.read_csv(ROOT/'results/indices/observed_indices.csv',index_col=0,parse_dates=True)
@lru_cache(maxsize=6)
def bundle(end):return joblib.load(ROOT/f'results/eof/fold_{end}.joblib')
def dates(lead,start,end):
    i=np.arange(2,540-lead);j=i+lead;keep=(TIMES[i].year>=start)&(TIMES[i].year<=end)&(TIMES[j].year>=start)&(TIMES[j].year<=end)
    return i[keep],j[keep]
def labels(end,target):
    y=OBS[target].values.copy();offset=np.zeros(12)
    if end!=2010:
        for m in range(1,13):offset[m-1]=y[(TIMES.year<=end)&(TIMES.month==m)].mean()
    return y-offset[TIMES.month-1],offset
def feature_matrix(end,group):
    b=bundle(end);parts=[];groups={};pos=0
    for name in GROUPS[group]:
        a=np.concatenate([np.roll(b[name].standard_pc,lag,axis=0) for lag in range(3)],axis=1);parts.append(a);groups[name]=list(range(pos,pos+a.shape[1]));pos+=a.shape[1]
    month=TIMES.month.values;parts.append(np.column_stack([np.sin(2*np.pi*(month-1)/12),np.cos(2*np.pi*(month-1)/12)]));groups['month']=[pos,pos+1]
    if group=='EQ-NS':groups['NS_joint']=groups['north']+groups['south']
    return np.concatenate(parts,axis=1),groups
@lru_cache(maxsize=12)
def cached_features(end,group):return feature_matrix(end,group)
def sample(end,group,lead,target,start,finish):
    x,g=cached_features(end,group);i,j=dates(lead,start,finish);y,offset=labels(end,target);return x[i],y[j],i,j,g
def make_model(kind,params,trees=500,seed=42):
    if kind=='RF':return RandomForestRegressor(n_estimators=int(trees),bootstrap=True,n_jobs=4,random_state=seed,**params)
    return make_pipeline(StandardScaler(),Ridge(**params))
def key(kind,group,target,L,end):return f'{kind}_{group}_{target}_L{L}_F{end}'
def candidate_pool():
    values=P['rf_candidates'];names=list(values);seed=[]
    for i in range(5):seed.append({n:values[n][i%len(values[n])] for n in names})
    random=list(ParameterSampler(values,n_iter=100,random_state=42));pool=[];seen=set()
    for row in seed+random:
        k=json.dumps(row,sort_keys=True)
        if k not in seen:pool.append(row);seen.add(k)
        if len(pool)==P['rf_search']['core_candidates']:break
    return pool

class Search:
    def __init__(self):
        path=ROOT/'results/models/training_score_cache.json';self.path=path;self.cache=json.loads(path.read_text()) if path.exists() else {};self.rows=[]
    def score(self,kind,group,target,L,p,end,start,finish,trees=100):
        token=json.dumps([kind,group,target,L,p,end,start,finish,trees],sort_keys=True)
        if token not in self.cache:
            x,y,*_=sample(end,group,L,target,1980,end);xv,yv,*_=sample(end,group,L,target,start,finish);m=make_model(kind,p,trees);m.fit(x,y);yp=m.predict(xv);self.cache[token]=metrics(yp,yv)
        return self.cache[token]
    def save(self):self.path.write_text(json.dumps(self.cache),encoding='utf-8')
    def select(self,kind,group,target,L,fold):
        pool=[{'alpha':v} for v in P['ridge_alpha']] if kind=='Ridge' else candidate_pool()[:P['rf_search']['core_candidates'] if target=='EMI' else P['rf_search']['auxiliary_candidates']]
        ranked=[];name=key(kind,group,target,L,fold['end'])
        for ci,p in enumerate(pool):
            vals=[self.score(kind,group,target,L,p,*inner) for inner in fold['inner']];rm=float(np.mean([a['RMSE'] for a in vals]));acc=float(np.mean([a['ACC'] for a in vals]));ranked.append((rm,ci,p));self.rows.append(dict(model=name,stage='structure',candidate=ci,params=json.dumps(p),trees=100 if kind=='RF' else 0,RMSE=rm,ACC=acc))
        if kind=='Ridge':best=min(ranked);self.save();return best[2],None,best[0]
        checked=[]
        for _,ci,p in sorted(ranked)[:P['rf_search']['shortlist']]:
            for trees in P['rf_search']['final_tree_candidates']:
                vals=[self.score(kind,group,target,L,p,*inner,trees) for inner in fold['inner']];rm=float(np.mean([a['RMSE'] for a in vals]));acc=float(np.mean([a['ACC'] for a in vals]));checked.append((rm,ci,trees,p));self.rows.append(dict(model=name,stage='tree_count',candidate=ci,params=json.dumps(p),trees=trees,RMSE=rm,ACC=acc))
        best=min(checked,key=lambda z:z[:3]);eligible=[z for z in checked if z[2]==500 and z[0]<=best[0]*(1+P['rf_search']['prefer500_tolerance'])];best=min(eligible,key=lambda z:z[:3]) if eligible else best;self.save();return best[3],best[2],best[0]

def raw_matrix(end,group):
    # Exact raw-field SPCA in original spatial input domains; equal field energy
    # avoids attributing more prior weight merely to a finer native grid.
    bb=bundle(end);parts=[];metadata={};pos=0;tr=TIMES.year<=end
    for name in GROUPS[group]:
        a=xr.open_dataarray(ROOT/f'data/{name}.nc').load();e=bb[name];v=a.values.reshape(540,-1).astype('float64')-e.climate[TIMES.month-1];x=v[:,e.mask];mean=x[tr].mean(0);x=np.where(np.isfinite(x),x,mean);sd=x[tr].std(0);good=sd>1e-9
        weight=e.w[good]/np.sqrt(np.sum(e.w[good]**2));z=(x[:,good]-mean[good])/sd[good]*weight;block=np.concatenate([np.roll(z,lag,axis=0) for lag in range(3)],axis=1);parts.append(block)
        metadata[name]={'start':pos,'cells':int(good.sum()),'features':block.shape[1],'grid_mask':e.mask.copy(),'good':good,'shape':e.shape,'lat':e.lat,'lon':e.lon,'grid_mean':mean[good],'grid_std':sd[good],'weight':weight};pos+=block.shape[1];a.close()
    m=TIMES.month.values;parts.append(np.column_stack([np.sin(2*np.pi*(m-1)/12),np.cos(2*np.pi*(m-1)/12)]));return np.concatenate(parts,axis=1),metadata
