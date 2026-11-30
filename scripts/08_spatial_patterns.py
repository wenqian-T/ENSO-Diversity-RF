"""Train-only index-to-SST regression: diagnostic reconstruction, not direct RF-field prediction."""
from modeling import *

def field_metric(p,o,w):
    err=p-o;pm=p-np.average(p,axis=1,weights=w)[:,None];om=o-np.average(o,axis=1,weights=w)[:,None];den=np.sqrt(np.sum(w*pm*pm,axis=1)*np.sum(w*om*om,axis=1));pcc=np.divide(np.sum(w*pm*om,axis=1),den,out=np.full(len(o),np.nan),where=den>1e-12);acc=corr(p,o);good=np.isfinite(acc);amp=np.sqrt(np.average(pm**2,axis=1,weights=w))/np.sqrt(np.average(om**2,axis=1,weights=w))
    return dict(RMSE=float(np.sqrt(np.average(err**2,axis=1,weights=w).mean())),MAE=float(np.average(abs(err),axis=1,weights=w).mean()),Bias=float(np.average(err,axis=1,weights=w).mean()),PCC=float(np.nanmean(pcc)),ACC=float(np.average(acc[good],weights=w[good])) if good.any() else np.nan,SpatialAmplitudeRatio=float(np.mean(amp)))

def main():
    assert (ROOT/'results/metrics/evaluation_QA.json').exists();a=xr.open_dataarray(ROOT/'data/sst_pacific_anomaly.nc').load().sel(lat=slice(-20,20),lon=slice(120,280));flat=a.values.reshape(540,-1);tr=TIMES.year<=2010;mask=np.isfinite(flat[tr]).all(0);oall=flat[:,mask];assert np.isfinite(oall).all();lat,lon=np.meshgrid(a.lat.values,a.lon.values,indexing='ij');w=np.cos(np.deg2rad(lat)).ravel()[mask]
    design=np.column_stack([np.ones(540),OBS[['Nino3','Nino4','EMI']].values]);coef_file=ROOT/'results/spatial_patterns/regression_coefficients.nc'
    if coef_file.exists():coef=xr.open_dataset(coef_file).coefficient.values.reshape(4,-1)[:,mask]
    else:
        coef=np.linalg.lstsq(design[tr],oall[tr],rcond=None)[0];fullcoef=np.full((4,*a.shape[1:]),np.nan);fullcoef.reshape(4,-1)[:,mask]=coef
        save_nc(xr.Dataset({'coefficient':(('term','lat','lon'),fullcoef)},coords={'term':['intercept','Nino3','Nino4','EMI'],'lat':a.lat,'lon':a.lon},attrs={'fit_period':'1980-2010 only','method':'ordinary least squares, independent observed-index regressors','condition_number':float(np.linalg.cond(design[tr]))}),'results/spatial_patterns/regression_coefficients.nc')
    methods=['Observed-index diagnostic','Persistence-Pattern','Ridge-EQ-Pattern','RF-EQ-Pattern','Ridge-EQ-NS-Pattern','RF-EQ-NS-Pattern','Persistence-Field','Legacy-RF-Field-EQ','Legacy-RF-Field-SUB'];predall=np.full((len(methods),len(P['leads']),120,*a.shape[1:]),np.nan,dtype='float32');accmaps=np.full((len(methods),len(P['leads']),*a.shape[1:]),np.nan,dtype='float32');rmsemaps=accmaps.copy();records=[];events=[];warm=[];inherited_leads=[]
    previous_predictions=ROOT/'results/spatial_patterns/pattern_predictions.nc'
    if previous_predictions.exists():
        old=xr.open_dataset(previous_predictions).load();skill_old=xr.open_dataset(ROOT/'results/spatial_patterns/spatial_skill.nc').load();inherited_leads=[int(v) for v in old.lead.values]
        for L in inherited_leads:
            ll=P['leads'].index(L);predall[:,ll]=old.SST_prediction.sel(lead=L).values;accmaps[:,ll]=skill_old.ACC.sel(lead=L).values;rmsemaps[:,ll]=skill_old.RMSE.sel(lead=L).values
        records=pd.read_csv(ROOT/'results/spatial_patterns/field_metrics.csv').to_dict('records');events=pd.read_csv(ROOT/'results/spatial_patterns/event_patterns.csv').to_dict('records');warm=pd.read_csv(ROOT/'results/spatial_patterns/warm_center.csv').to_dict('records');old.close();skill_old.close()
    # Legacy field archives use the same ERSST grid and months, but different task/configuration.
    legacy_root=PREVIOUS if (PREVIOUS/'data/processed/target.nc').exists() else ROOT/'source_archive/legacy_field'
    previous=xr.open_dataarray(legacy_root/'data/processed/target.nc').load();oldmask=np.isfinite(previous.values[:372]).all(0).ravel();assert np.array_equal(mask,oldmask);assert np.nanmax(abs(previous.values-a.values))<2e-5
    def mapfull(x):
        z=np.full((len(x),mask.size),np.nan);z[:,mask]=x;return z.reshape(len(x),*a.shape[1:])
    equatorial=(abs(a.lat.values)<=5);along=(a.lon.values>=160)&(a.lon.values<=270)
    def center(x):
        full=mapfull(x)[:,equatorial][:,:,along];lats=a.lat.values[equatorial];ww=np.cos(np.deg2rad(lats))[None,:,None];z=np.nansum(full*ww,axis=1)/np.nansum(np.where(np.isfinite(full),ww,np.nan),axis=1);return a.lon.values[along][np.nanargmax(z,axis=1)]
    for ll,L in enumerate(P['leads']):
        if L in inherited_leads:continue
        i,j=dates(L,2015,2024);o=oall[j];pred={'Observed-index diagnostic':design[j]@coef,'Persistence-Pattern':design[i]@coef,'Persistence-Field':oall[i]}
        for name in ['Ridge-EQ','RF-EQ','Ridge-EQ-NS','RF-EQ-NS']:
            pp=[np.load(ROOT/f'results/predictions/{name}_{index}_L{L}_test.npz')['pred'] for index in ['Nino3','Nino4','EMI']];pred[name+'-Pattern']=np.column_stack([np.ones(len(i)),*pp])@coef
        for label,legacy in [('Legacy-RF-Field-EQ','RF_CTL'),('Legacy-RF-Field-SUB','RF_SUB')]:
            source=legacy_root/f'results/predictions/{legacy}_L{L}_test.npz'
            if source.exists():
                z=np.load(source);assert np.array_equal(z['init'],i) and np.array_equal(z['target'],j);pred[label]=z['pred']
        oc=center(o);wm=OBS.Nino34.values[j]>.5
        for name in methods:
            if name not in pred:continue # No legacy9month field model exists; do not invent it.
            p=pred[name];records.append(dict(model=name,lead=L,N=len(o),**field_metric(p,o,w)));predall[methods.index(name),ll,i-420]=mapfull(p);accmaps[methods.index(name),ll]=mapfull(corr(p,o)[None])[0];rmsemaps[methods.index(name),ll]=mapfull(np.sqrt(np.mean((p-o)**2,axis=0))[None])[0]
            pc=center(p);warm.append(dict(model=name,lead=L,warm_months=int(wm.sum()),center_abs_error_degrees=float(np.mean(abs(pc[wm]-oc[wm]))),center_bias_degrees=float(np.mean(pc[wm]-oc[wm])),definition='Longitude of maximum5S-5N area-mean SSTA between160E and90W; warm months observed Nino34>0.5C, not an event classification.'))
            for label,date in [('2015/16','2015-11-01'),('2023/24','2023-11-01')]:
                at=np.flatnonzero(TIMES[j]==pd.Timestamp(date))[0];events.append(dict(model=name,lead=L,event=label,date=date,observed_warm_center=float(oc[at]),predicted_warm_center=float(pc[at]),center_error_degrees=float(pc[at]-oc[at]),**field_metric(p[at:at+1],o[at:at+1],w)))
    init=TIMES[420:];valid=np.array([init+pd.DateOffset(months=L) for L in P['leads']],dtype='datetime64[ns]');save_nc(xr.Dataset({'SST_prediction':(('model','lead','init_time','lat','lon'),predall),'valid_time':(('lead','init_time'),valid)},coords={'model':methods,'lead':P['leads'],'init_time':init,'lat':a.lat,'lon':a.lon},attrs={'units':'degree_C','warning':'Index-driven reconstruction except explicitly named legacy/direct field methods; observed-index diagnostic uses observations and is not a forecast.'}),'results/spatial_patterns/pattern_predictions.nc')
    save_nc(xr.Dataset({'ACC':(('model','lead','lat','lon'),accmaps),'RMSE':(('model','lead','lat','lon'),rmsemaps)},coords={'model':methods,'lead':P['leads'],'lat':a.lat,'lon':a.lon}),'results/spatial_patterns/spatial_skill.nc')
    pd.DataFrame(records).to_csv(ROOT/'results/spatial_patterns/field_metrics.csv',index=False);pd.DataFrame(events).to_csv(ROOT/'results/spatial_patterns/event_patterns.csv',index=False);pd.DataFrame(warm).to_csv(ROOT/'results/spatial_patterns/warm_center.csv',index=False);dump('results/spatial_patterns/spatial_QA.json',{'status':'passed','train_only_regression':True,'design_condition':float(np.linalg.cond(design[tr])),'mask_legacy_matches':True,'legacy_new_SST_max_difference':float(np.nanmax(abs(previous.values-a.values))),'not_direct_RF_field_prediction':True});log.info('Task7 spatial pattern QA passed')

if __name__=='__main__':main()
