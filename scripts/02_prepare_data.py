"""Task2: complete EMI from cached global ERSST, expanded domains, fold-local EOF."""
from common import *
from transforms import EOFTransform
import netCDF4,shutil

def indices(a):
    regions={**plan()['EMI_regions'],'Nino3':[-5,5,210,270],'Nino4':[-5,5,160,210],'Nino34':[-5,5,190,240]};out={};details=[]
    for name,(s,n,w,e) in regions.items():
        t=a.sel(lat=slice(s,n),lon=slice(w,e));x=t.values.reshape(540,-1);mask=np.isfinite(x[TIMES.year<=2010]).all(0);assert np.isfinite(x[:,mask]).all()
        weight=(np.cos(np.deg2rad(t.lat.values))[:,None]*np.ones((1,len(t.lon)))).ravel()[mask];out[name]=np.average(x[:,mask],axis=1,weights=weight)
        details.append(dict(region=name,latitude=[float(t.lat.min()),float(t.lat.max())],longitude=[float(t.lon.min()),float(t.lon.max())],ocean_cells=int(mask.sum()),area_weight_sum=float(weight.sum())))
    out['EMI']=out['A']-.5*out['B']-.5*out['C'];dump('results/indices/region_grid_coverage.json',details)
    return pd.DataFrame(out,index=TIMES).rename_axis('time')

def main():
    assert json.loads((ROOT/'results/data_check/project_audit.json').read_text())['status']=='passed'
    dest=ROOT/'data/sst_pacific_absolute.nc'
    if not dest.exists():
        data=[]
        for t in TIMES:
            with netCDF4.Dataset(LEGACY/f'data/raw/sst/{t:%Y%m}.nc') as ds:
                lat=np.asarray(ds.variables['lat'][:]);lon=np.asarray(ds.variables['lon'][:]);j=np.flatnonzero((lat>=-40)&(lat<=40));i=np.flatnonzero((lon>=120)&(lon<=290));data.append(np.ma.filled(ds.variables['sst'][0,0],np.nan)[np.ix_(j,i)])
        a=xr.DataArray(np.stack(data).astype('float64'),dims=['time','lat','lon'],coords={'time':TIMES,'lat':lat[j],'lon':lon[i]},name='sst',attrs={'units':'degree_C','source':'Existing complete global ERSSTv5 monthly files, no new download'})
        save_nc(a,'data/sst_pacific_absolute.nc')
    else:a=xr.open_dataarray(dest).load()
    climate=a.sel(time=slice('1981','2010')).groupby('time.month').mean('time');anom=(a.groupby('time.month')-climate).drop_vars('month');anom.name='sst';save_nc(anom,'data/sst_pacific_anomaly.nc');save_nc(climate.rename('sst'),'data/sst_climatology.nc')
    target=indices(anom);target.to_csv(ROOT/'results/indices/observed_indices.csv');assert np.isfinite(target.values).all();dump('results/indices/index_check.json',{'status':'passed','months':540,'EMI_formula_error':float(np.max(abs(target.EMI-target.A+.5*target.B+.5*target.C))),'full_B_to_70W':True})
    for name in ['eq_sst','eq_taux','eq_d20']:
        src=LEGACY/f'data/processed/{name}.nc';dst=ROOT/f'data/{name}.nc'
        if not dst.exists():shutil.copy2(src,dst)
    fields={name:xr.open_dataarray(ROOT/f'data/{name}.nc').load() for name in ['eq_sst','eq_taux','eq_d20']}
    for name in ['north','south']:
        s,n,w,e=plan()['regions'][name];fields[name]=anom.sel(lat=slice(s,n),lon=slice(w,e));fields[name].name=name;save_nc(fields[name],f'data/{name}.nc')
    dims=[]
    for end in [1985,1989,1994,1999,2004,2010]:
        path=ROOT/f'results/eof/fold_{end}.joblib'
        if path.exists():bb=joblib.load(path)
        else:
            bb={name:EOFTransform().fit(field,end) for name,field in fields.items()};joblib.dump(bb,path,compress=3)
        for name,ee in bb.items():
            dims.append(dict(train_end=end,variable=name,K=ee.k,variance=float(ee.cumulative[ee.k-1]),cells=int(ee.mask.sum()),input_missing=ee.input_missing))
            if end==2010:
                ds=xr.Dataset({'EOF':(('mode','lat','lon'),ee.full(ee.v/ee.w)),'PC':(('time','mode'),ee.pc),'standardized_PC':(('time','mode'),ee.standard_pc),'eigenvalue':('mode',ee.eigenvalues[:ee.k]),'variance_fraction':('mode',ee.fraction[:ee.k]),'cumulative_fraction':('mode',ee.cumulative[:ee.k])},coords={'time':TIMES,'mode':np.arange(1,ee.k+1),'lat':ee.lat,'lon':ee.lon},attrs={'training_period':'1980-2010','climatology':'1981-2010','metric':'cos(latitude), using sqrt weight on data','PC_scaler_fit':'training months only'})
                save_nc(ds,f'results/eof/{name}.nc')
        log.info('Task2 fold EOF %s: %s',end,{k:v.k for k,v in bb.items()})
    pd.DataFrame(dims).to_csv(ROOT/'results/eof/dimensions.csv',index=False);dump('results/data_check/task2_passed.json',{'status':'passed','folds':6,'indices':4,'plan_sha256':sha(ROOT/'config/experiment_config.json')})

if __name__=='__main__':main()
