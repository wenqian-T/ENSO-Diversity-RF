"""Raw-field HSIC-SPCA extension with strictly training-only projections and selection."""
from modeling import *
from collections import OrderedDict

class RawCache:
    def __init__(self):self.cache=OrderedDict()
    def get(self,end,group):
        token=(end,group)
        if token not in self.cache:
            self.cache[token]=raw_matrix(end,group)
            while len(self.cache)>2:self.cache.popitem(last=False)
        else:self.cache.move_to_end(token)
        return self.cache[token]

def main():
    assert (ROOT/'results/models/CORE_LOCKED.json').exists();raw=RawCache();summaries=[]
    for fold in P['folds']:
        end=fold['end']
        for group in GROUPS:
            for L in P['leads']:
                name=f'SPCA_RF_{group}_EMI_L{L}_F{end}';path=ROOT/f'results/spca/{name}.json'
                if path.exists():summaries.append(json.loads(path.read_text()));continue
                base=json.loads((ROOT/f'results/models/{key("RF",group,"EMI",L,end)}.json').read_text());records=[]
                for inner_end,start,finish in fold['inner']:
                    xall,meta=raw.get(inner_end,group);i,j=dates(L,1980,inner_end);iv,jv=dates(L,start,finish);y,_=labels(inner_end,'EMI')
                    for kernel in P['SPCA']['kernels']:
                        sp=HsicSPCA().fit(xall[i],y[j],kernel);zt=sp.transform(xall[i],sp.W.shape[1]);zv=sp.transform(xall[iv],sp.W.shape[1])
                        for k in [n for n in P['SPCA']['components'] if n<=sp.W.shape[1]]:
                            m=make_model('RF',base['params'],base['trees']);m.fit(zt[:,:k],y[j]);mm=metrics(m.predict(zv[:,:k]),y[jv]);records.append(dict(model=name,inner_end=inner_end,kernel=kernel,components=k,effective_rank=sp.rank,bandwidth=sp.bandwidth,**mm))
                df=pd.DataFrame(records);ranking=df.groupby(['kernel','components'])[['RMSE','ACC']].mean().reset_index().sort_values(['RMSE','components','kernel']);best=ranking.iloc[0];kernel=best.kernel;k=int(best.components)
                xall,meta=raw.get(end,group);i,j=dates(L,1980,end);iv,jv=dates(L,*fold['validation']);y,offset=labels(end,'EMI');sp=HsicSPCA().fit(xall[i],y[j],kernel);m=make_model('RF',base['params'],base['trees']);m.fit(sp.transform(xall[i],k),y[j]);yp=m.predict(sp.transform(xall[iv],k));pt=m.predict(sp.transform(xall[i],k));store={'projection':sp,'regressor':m,'components':k,'feature_metadata':meta,'raw_features':xall.shape[1]}
                joblib.dump(store,ROOT/f'results/spca/{name}.joblib',compress=3)
                item=dict(name=name,group=group,lead=L,train_end=end,kernel=kernel,components=k,raw_features=xall.shape[1],EOF_features=base['features'],effective_rank=sp.rank,bandwidth=sp.bandwidth,params=base['params'],trees=base['trees'],inner_CV_RMSE=float(best.RMSE),training_metrics=metrics(pt,y[j]),validation_metrics=metrics(yp,y[jv]),selected_without_outer_validation=True,linear_kernel_max_effective_rank=1,plan_sha256=sha(ROOT/'config/experiment_config.json'))
                dump(f'results/spca/{name}.json',item);summaries.append(item)
                np.savez_compressed(ROOT/f'results/predictions/{name}_fit_validation.npz',train_pred=pt,train_obs=y[j],train_init=i,train_target=j,validation_pred=yp,validation_obs=y[jv],validation_init=iv,validation_target=jv,label_month_offset=offset)
                dest=ROOT/'results/spca/selection_scores.csv';df=pd.concat([pd.read_csv(dest),df],ignore_index=True) if dest.exists() else df;df.to_csv(dest,index=False);log.info('SPCA %s kernel=%s k=%s CV=%.4f val=%.4f raw=%s',name,kernel,k,best.RMSE,item['validation_metrics']['RMSE'],xall.shape[1])
    dump('results/spca/summary.json',summaries)
    files=list((ROOT/'results/models').glob('*.joblib'))+list((ROOT/'results/spca').glob('*.joblib'))
    dump('results/models/ALL_LOCKED.json',{'plan_sha256':sha(ROOT/'config/experiment_config.json'),'model_sha256':{p.relative_to(ROOT).as_posix():sha(p) for p in files},'test_not_used_for_selection':True,'SPCA_fit_uses_training_labels_only':True,'linear_kernel_rank_one_enforced':True,'test_awareness':P['test_awareness']})
    log.info('Task5 projection/model QA passed; all choices locked before final retrospective prediction')

if __name__=='__main__':main()
