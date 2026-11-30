"""Reuse original-v1 lead9 direct-field forecasts as explicitly distinct auxiliary references.
The preceding v2 field reanalysis has only3/6month leads. Do not silently mix
v1 lead9 with v2 lead3/6 under one method name, and do not retrain legacy models.
"""
from modeling import *
import importlib.util,shutil

def main():
 marker=ROOT/'results/spatial_patterns/earlier_field_QA.json'
 if marker.exists():log.info('Earlier field reference already verified; reused');return
 archive=ROOT/'source_archive/legacy_initial';original=LEGACY;source=original if (original/'results/predictions/RF_CTL_L9_test.npz').exists() else archive
 spec=importlib.util.spec_from_file_location('pattern_metrics',ROOT/'scripts/08_spatial_patterns.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
 a=xr.open_dataarray(ROOT/'data/sst_pacific_anomaly.nc').load().sel(lat=slice(-20,20),lon=slice(120,280));old=xr.open_dataarray(source/'data/processed/target.nc').load();mask=np.isfinite(a.values[:372]).all(0).ravel();assert np.array_equal(mask,np.isfinite(old.values[:372]).all(0).ravel());difference=float(np.nanmax(abs(a.values-old.values)));assert difference<2e-5
 lat,lon=np.meshgrid(a.lat.values,a.lon.values,indexing='ij');w=np.cos(np.deg2rad(lat)).ravel()[mask];i,j=dates(9,2015,2024);o=a.values.reshape(540,-1)[j][:,mask]
 ds=xr.open_dataset(ROOT/'results/spatial_patterns/pattern_predictions.nc').load();sk=xr.open_dataset(ROOT/'results/spatial_patterns/spatial_skill.nc').load();labels=['Legacy-v1-RF-Field-EQ','Legacy-v1-RF-Field-NS'];allnames=list(ds.model.values)+labels;ds=ds.reindex(model=allnames);sk=sk.reindex(model=allnames);records=[];events=[];warm=[];sources=[]
 def full(x):
  z=np.full((len(x),mask.size),np.nan,dtype='float32');z[:,mask]=x;return z.reshape(len(x),*a.shape[1:])
 def center(x):
  eq=abs(a.lat.values)<=5;xx=(a.lon.values>=160)&(a.lon.values<=270);field=full(x)[:,eq][:,:,xx];ww=np.cos(np.deg2rad(a.lat.values[eq]))[None,:,None];z=np.nansum(field*ww,axis=1)/np.nansum(np.where(np.isfinite(field),ww,np.nan),axis=1);return a.lon.values[xx][np.nanargmax(z,axis=1)]
 oc=center(o);wm=OBS.Nino34.values[j]>.5
 for label,model in zip(labels,['RF_CTL','RF_NS_SUB']):
  src=source/f'results/predictions/{model}_L9_test.npz';z=np.load(src);assert np.array_equal(z['init'],i) and np.array_equal(z['target'],j);pred=z['pred'];assert pred.shape==o.shape and np.isfinite(pred).all()
  dst=archive/f'results/predictions/{model}_L9_test.npz';dst.parent.mkdir(parents=True,exist_ok=True)
  if src.resolve()!=dst.resolve():shutil.copy2(src,dst)
  sources.append({'source':str(src),'archived':dst.relative_to(ROOT).as_posix(),'sha256':sha(dst)})
  ds.SST_prediction.loc[dict(model=label,lead=9,init_time=TIMES[i])]=full(pred);sk.ACC.loc[dict(model=label,lead=9)]=full(corr(pred,o)[None])[0];sk.RMSE.loc[dict(model=label,lead=9)]=full(np.sqrt(np.mean((pred-o)**2,axis=0))[None])[0]
  records.append(dict(model=label,lead=9,N=len(i),**module.field_metric(pred,o,w)));pc=center(pred);warm.append(dict(model=label,lead=9,warm_months=int(wm.sum()),center_abs_error_degrees=float(np.mean(abs(pc[wm]-oc[wm]))),center_bias_degrees=float(np.mean(pc[wm]-oc[wm])),definition='Earlier-v1 direct field; same warm-center diagnostic as main experiment; different configuration, auxiliary only.'))
  for event,date in [('2015/16','2015-11-01'),('2023/24','2023-11-01')]:
   at=np.flatnonzero(TIMES[j]==pd.Timestamp(date))[0];events.append(dict(model=label,lead=9,event=event,date=date,observed_warm_center=float(oc[at]),predicted_warm_center=float(pc[at]),center_error_degrees=float(pc[at]-oc[at]),**module.field_metric(pred[at:at+1],o[at:at+1],w)))
 targetdest=archive/'data/processed/target.nc';targetdest.parent.mkdir(parents=True,exist_ok=True)
 if (source/'data/processed/target.nc').resolve()!=targetdest.resolve():shutil.copy2(source/'data/processed/target.nc',targetdest)
 if (source/'config.yaml').exists() and (source/'config.yaml').resolve()!=(archive/'config.yaml').resolve():shutil.copy2(source/'config.yaml',archive/'config.yaml')
 ds.close();sk.close();save_nc(ds,'results/spatial_patterns/pattern_predictions.nc');save_nc(sk,'results/spatial_patterns/spatial_skill.nc')
 for name,rows in [('field_metrics',records),('event_patterns',events),('warm_center',warm)]:
  path=ROOT/f'results/spatial_patterns/{name}.csv';pd.concat([pd.read_csv(path),pd.DataFrame(rows)],ignore_index=True).to_csv(path,index=False)
 dump('results/spatial_patterns/earlier_field_QA.json',{'status':'passed','version':'Original-v1, distinct from preceding-v2 field reanalysis','source_forecasts':sources,'SST_max_difference':difference,'same_native_mask':True,'same_init_and_target_months':True,'retrained':False,'interpretation':'Auxiliary archive reuse only; not a controlled method comparison against current3/6/9index models.'});log.info('Reused2earlier-v1 lead9field predictions; kept version labels distinct')
if __name__=='__main__':main()
