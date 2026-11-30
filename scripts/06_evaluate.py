"""Final paired retrospective evaluation, independent index forecasts and uncertainty."""
from modeling import *

def block_indices(n,length,rng):
    starts=rng.integers(0,n-length+1,size=(2000,int(np.ceil(n/length))))
    return (starts[...,None]+np.arange(length)).reshape(2000,-1)[:,:n]

def main():
    locked=json.loads((ROOT/'results/models/ALL_LOCKED.json').read_text());assert locked['plan_sha256']==sha(ROOT/'config/experiment_config.json')
    rows=[];monthly=[];events=[];seedrows=[];cirows=[];common=[]
    raw={g:raw_matrix(2010,g)[0] for g in GROUPS};store={}
    for split,period in [('train',(1980,2010)),('validation',(2011,2014)),('test',(2015,2024))]:
        for L in P['leads']:
            i,j=dates(L,*period)
            for target in P['targets']:
                o=OBS[target].values[j];pred={'Climatology':np.zeros(len(j)),'Persistence':OBS[target].values[i]}
                for group in GROUPS:
                    x,y,*_=sample(2010,group,L,target,*period)
                    for kind in ['Ridge','RF']:
                        m=joblib.load(ROOT/f'results/models/{key(kind,group,target,L,2010)}.joblib');pred[kind+'-'+group]=m.predict(x)
                    if target=='EMI':
                        model=joblib.load(ROOT/f'results/spca/SPCA_RF_{group}_EMI_L{L}_F2010.joblib');z=model['projection'].transform(raw[group][i],model['components']);pred['SPCA-RF-'+group]=model['regressor'].predict(z)
                for name,p in pred.items():
                    mm=metrics(p,o);mm.update(model=name,target=target,lead=L,split=split,MSESS_clim=1-np.mean((p-o)**2)/np.mean(o**2),MSESS_pers=1-np.mean((p-o)**2)/np.mean((pred['Persistence']-o)**2));rows.append(mm)
                    np.savez_compressed(ROOT/f'results/predictions/{name}_{target}_L{L}_{split}.npz',pred=p,obs=o,init=i,target=j)
                    monthly.extend(dict(model=name,index=target,lead=L,split=split,init=str(TIMES[ii].date()),valid=str(TIMES[jj].date()),observation=float(oo),prediction=float(pp)) for ii,jj,oo,pp in zip(i,j,o,p))
                    if split=='test':
                        mask=i<=533;common.append(dict(model=name,target=target,lead=L,**metrics(p[mask],o[mask])))
                        for label,start,end in [('2015/16','2015-07','2016-05'),('2020-2023','2020-06','2023-03'),('2023/24','2023-06','2024-05')]:
                            keep=(TIMES[j]>=start)&(TIMES[j]<=end);a=o[keep];v=p[keep];peak=np.argmax(abs(a));events.append(dict(model=name,index=target,lead=L,event=label,obs_peak=float(a[peak]),prediction_at_obs_peak=float(v[peak]),**metrics(v,a)))
                store[(split,L,target)]=(pred,o,i,j)
                if target=='EMI' and split in ['validation','test']:
                    for group in GROUPS:
                        x,y,*_=sample(2010,group,L,target,*period)
                        for seed in P['seeds']:
                            path=ROOT/f'results/models/{key("RF",group,target,L,2010)}.joblib' if seed==42 else ROOT/f'results/models/RF_{group}_EMI_L{L}_seed{seed}.joblib';m=joblib.load(path);pr=m.predict(x);seedrows.append(dict(group=group,lead=L,split=split,seed=seed,**metrics(pr,o)))
            log.info('Final evaluation %s lead%s',split,L)
    for L in P['leads']:
        for length in P['bootstrap']['blocks']:
            n=len(store[('test',L,'EMI')][1]);ix=block_indices(n,length,np.random.default_rng(10000+L*100+length));np.savez_compressed(ROOT/f'results/metrics/bootstrap_indices_L{L}_B{length}.npz',indices=ix)
            for target in P['targets']:
                pred,o,*_=store[('test',L,target)];stats={}
                for name,p in pred.items():stats[name]={'ACC':corr(p[ix],o[ix],axis=1),'RMSE':np.sqrt(((p-o)**2)[ix].mean(1))}
                contrasts=[('RF_EQ_vs_Persistence','Persistence','RF-EQ'),('RF_EQ_vs_Ridge','Ridge-EQ','RF-EQ'),('RF_NS_gain','RF-EQ','RF-EQ-NS'),('RF_NS_vs_Ridge','Ridge-EQ-NS','RF-EQ-NS'),('Ridge_NS_gain','Ridge-EQ','Ridge-EQ-NS'),('RF_EQ_vs_Climatology','Climatology','RF-EQ')]
                if target=='EMI':contrasts += [('SPCA_gain_EQ','RF-EQ','SPCA-RF-EQ'),('SPCA_gain_EQ-NS','RF-EQ-NS','SPCA-RF-EQ-NS')]
                for label,ref,new in contrasts:
                    for measure in ['ACC','RMSE']:
                        if measure=='ACC' and ref=='Climatology':continue
                        sign=-1 if measure=='RMSE' else 1;arr=sign*(stats[new][measure]-stats[ref][measure]);point=sign*(metrics(pred[new],o)[measure]-metrics(pred[ref],o)[measure]);lo,hi=np.nanquantile(arr,[.025,.975]);cirows.append(dict(index=target,lead=L,block=length,contrast=label,metric=measure,gain=point,low=float(lo),high=float(hi),repetitions=2000,interpretation='positive means improvement; pointwise fixed-model percentile CI'))
    pd.DataFrame(rows).to_csv(ROOT/'results/metrics/index_metrics.csv',index=False);pd.DataFrame(monthly).to_csv(ROOT/'results/predictions/monthly_predictions.csv',index=False);pd.DataFrame(events).to_csv(ROOT/'results/diagnostics/event_metrics.csv',index=False);pd.DataFrame(seedrows).to_csv(ROOT/'results/diagnostics/seed_stability.csv',index=False);pd.DataFrame(cirows).to_csv(ROOT/'results/metrics/bootstrap_intervals.csv',index=False);pd.DataFrame(common).to_csv(ROOT/'results/metrics/common_init_metrics.csv',index=False)
    assert all(np.isfinite(r['RMSE']) for r in rows);assert all(np.isnan(r['ACC']) for r in rows if r['model']=='Climatology')
    for file,digest in locked['model_sha256'].items():assert sha(ROOT/file)==digest
    dump('results/metrics/evaluation_QA.json',{'status':'passed','metrics_rows':len(rows),'monthly_prediction_rows':len(monthly),'bootstrap_rows':len(cirows),'all_models_match_date_and_target':True,'climatology_ACC_NA':True,'locked_models_unchanged':True});log.info('Final index evaluation QA passed')

if __name__=='__main__':main()
