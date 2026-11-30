"""Nested chronological selection for independent single-output index models."""
from modeling import *

def main():
    assert json.loads((ROOT/'results/data_check/task2_passed.json').read_text())['status']=='passed'
    search=Search();records=[];fold_metrics=[];counts=[]
    for fold in P['folds']:
        end=fold['end'];vs,ve=fold['validation']
        for target in P['targets']:
            for L in P['leads']:
                for group in GROUPS:
                    for kind in ['Ridge','RF']:
                        name=key(kind,group,target,L,end);path=ROOT/f'results/models/{name}.json'
                        if path.exists():records.append(json.loads(path.read_text()));continue
                        p,trees,cv=search.select(kind,group,target,L,fold);x,y,i,j,g=sample(end,group,L,target,1980,end);xv,yv,iv,jv,_=sample(end,group,L,target,vs,ve);m=make_model(kind,p,trees or 500);m.fit(x,y);yp=m.predict(xv);yptr=m.predict(x);local,offset=labels(end,target)
                        item=dict(name=name,kind=kind,group=group,target=target,lead=L,train_end=end,validation=[vs,ve],params=p,trees=trees,seed=42,training_CV_RMSE=cv,training_metrics=metrics(yptr,y),validation_metrics=metrics(yp,yv),features=x.shape[1],samples=len(x),PC_counts={n:bundle(end)[n].k for n in GROUPS[group]},plan_sha256=sha(ROOT/'config/experiment_config.json'))
                        joblib.dump(m,ROOT/f'results/models/{name}.joblib',compress=3);dump(f'results/models/{name}.json',item);records.append(item)
                        np.savez_compressed(ROOT/f'results/predictions/{name}_fit_validation.npz',train_pred=yptr,train_obs=y,train_init=i,train_target=j,validation_pred=yp,validation_obs=yv,validation_init=iv,validation_target=jv,label_month_offset=offset)
                        counts.append(dict(model=name,train_N=len(x),validation_N=len(xv),features=x.shape[1],first_train_init=str(TIMES[i[0]].date()),last_train_target=str(TIMES[j[-1]].date()),first_validation_init=str(TIMES[iv[0]].date()),first_validation_target=str(TIMES[jv[0]].date()),last_validation_target=str(TIMES[jv[-1]].date()),target_overlap=bool(set(j)&set(jv))))
                        assert max(j)<min(iv) and not(set(j)&set(jv));log.info('Fit %s CV=%.4f val=%.4f trees=%s',name,cv,item['validation_metrics']['RMSE'],trees)
                    if search.rows:
                        path=ROOT/'results/diagnostics/hyperparameter_search.csv';df=pd.DataFrame(search.rows)
                        if path.exists():df=pd.concat([pd.read_csv(path),df],ignore_index=True)
                        df.to_csv(path,index=False);search.rows=[]
        log.info('Completed outer fold ending %s',end)
    # Persist complete summaries even on resumed runs.
    records=[json.loads(p.read_text()) for p in (ROOT/'results/models').glob('*_F*.json')]
    for r in records:
        for split,field in [('train','training_metrics'),('validation','validation_metrics')]:fold_metrics.append(dict(model=r['name'],kind=r['kind'],group=r['group'],target=r['target'],lead=r['lead'],train_end=r['train_end'],split=split,**r[field]))
    pd.DataFrame(fold_metrics).to_csv(ROOT/'results/metrics/fold_metrics.csv',index=False)
    # Recreate date inventory without rerunning any fit.
    counts=[]
    for r in records:
        fold=next(f for f in P['folds'] if f['end']==r['train_end']);i,j=dates(r['lead'],1980,r['train_end']);iv,jv=dates(r['lead'],*fold['validation']);counts.append(dict(model=r['name'],train_N=len(i),validation_N=len(iv),features=r['features'],train_start=str(TIMES[i[0]].date()),train_end=str(TIMES[j[-1]].date()),validation_start=str(TIMES[jv[0]].date()),validation_end=str(TIMES[jv[-1]].date()),target_overlap=False))
    pd.DataFrame(counts).to_csv(ROOT/'results/data_check/fold_samples.csv',index=False)
    # Same five seeds for both physical-information configurations.
    for group in GROUPS:
        for L in P['leads']:
            item=next(r for r in records if r['kind']=='RF' and r['group']==group and r['lead']==L and r['target']=='EMI' and r['train_end']==2010);x,y,*_=sample(2010,group,L,'EMI',1980,2010)
            for seed in P['seeds']:
                if seed==42:continue
                path=ROOT/f'results/models/RF_{group}_EMI_L{L}_seed{seed}.joblib'
                if not path.exists():m=make_model('RF',item['params'],item['trees'],seed);m.fit(x,y);joblib.dump(m,path,compress=3)
    dump('results/models/CORE_LOCKED.json',{'models':records,'plan_sha256':sha(ROOT/'config/experiment_config.json'),'model_sha256':{p.name:sha(p) for p in (ROOT/'results/models').glob('*.joblib')},'test_not_used_by_selection':True,'test_awareness':P['test_awareness']})
    log.info('Task3/4 CV QA passed; all core model choices locked without test inference')

if __name__=='__main__':main()
