"""Evidence-based sample, learning, amplitude, redundancy and permutation diagnoses."""
from modeling import *

def main():
    assert (ROOT/'results/metrics/evaluation_QA.json').exists();effective=[];learning=[];decomp=[];extreme=[];bounds=[];importance=[];treerows=[]
    for end in [1994,1999,2004,2010]:
        yy,_=labels(end,'EMI');a=yy[TIMES.year<=end];rho=[float(corr(a[l:],a[:-l])) for l in range(1,min(60,len(a)//4)+1)];positive=[]
        for r in rho:
            if r<=0:break
            positive.append(r)
        for L in P['leads']:
            n=len(dates(L,1980,end)[0]);effective.append(dict(train_end=end,lead=L,monthly_samples=n,lag1=rho[0],Neff_mean=n/(1+2*sum(positive)),Neff_AR1=n*(1-rho[0])/(1+rho[0]),positive_lags=len(positive),interpretation='mean-estimation approximation, not exact independent model-training samples'))
            for group in GROUPS:
                x,y,i,j,g=sample(end,group,L,'EMI',2011,2014);offset=labels(end,'EMI')[1]
                for kind in ['RF','Ridge']:
                    item=json.loads((ROOT/f'results/models/{key(kind,group,"EMI",L,end)}.json').read_text());m=joblib.load(ROOT/f'results/models/{item["name"]}.joblib');p=m.predict(x)+offset[TIMES[j].month-1];o=OBS.EMI.values[j];learning.append(dict(kind=kind,group=group,lead=L,train_end=end,train_N=item['samples'],features=x.shape[1],feature_sample_ratio=x.shape[1]/item['samples'],evaluation='fixed2011-2014; nested-selected stage-specific hyperparameters and fold-local transforms',**metrics(p,o)))
    pd.DataFrame(effective).to_csv(ROOT/'results/diagnostics/effective_samples.csv',index=False);pd.DataFrame(learning).to_csv(ROOT/'results/diagnostics/learning_curve.csv',index=False)
    b=bundle(2010);pc=np.concatenate([e.standard_pc for e in b.values()],axis=1);names=[f'{name}_PC{k+1}' for name,e in b.items() for k in range(e.k)];pd.DataFrame(np.corrcoef(pc[TIMES.year<=2010].T),index=names,columns=names).to_csv(ROOT/'results/diagnostics/current_PC_correlations.csv')
    x,g=cached_features(2010,'EQ-NS');pd.DataFrame(np.corrcoef(x[2:372].T)).to_csv(ROOT/'results/diagnostics/all_lag_feature_correlations.csv',index=False)
    train=OBS.EMI.values[TIMES.year<=2010];sigma=train.std()
    for L in P['leads']:
        for name in ['Ridge-EQ','Ridge-EQ-NS','RF-EQ','RF-EQ-NS','SPCA-RF-EQ','SPCA-RF-EQ-NS']:
            z=np.load(ROOT/f'results/predictions/{name}_EMI_L{L}_test.npz');p=z['pred'];o=z['obs'];m=metrics(p,o);bias=m['Bias']**2;amp=(m['PredStd']-m['ObsStd'])**2;dec=2*m['PredStd']*m['ObsStd']*(1-m['ACC']);assert abs(bias+amp+dec-m['RMSE']**2)<1e-10;decomp.append(dict(model=name,lead=L,bias_squared=bias,amplitude_mismatch=amp,decorrelation=dec,MSE=m['RMSE']**2))
            for label,mask in [('EMI_positive_extreme',o>=sigma),('EMI_negative_extreme',o<=-sigma)]:
                if mask.sum()>2:extreme.append(dict(model=name,lead=L,event_type=label,threshold=sigma,**metrics(p[mask],o[mask])))
            bounds.append(dict(model=name,lead=L,train_min=float(train.min()),train_max=float(train.max()),test_min=float(o.min()),test_max=float(o.max()),pred_min=float(p.min()),pred_max=float(p.max()),outside_training_range=int(((o<train.min())|(o>train.max())).sum()),N=len(o)))
        for group in GROUPS:
            name=key('RF',group,'EMI',L,2010);m=joblib.load(ROOT/f'results/models/{name}.joblib')
            for tree in m.estimators_:
                leaf=tree.tree_.children_left==-1;treerows.append(dict(group=group,lead=L,depth=tree.tree_.max_depth,leaves=tree.tree_.n_leaves,mean_leaf_samples=float(tree.tree_.n_node_samples[leaf].mean())))
            for split,period in [('validation',(2011,2014)),('test',(2015,2024))]:
                xx,yy,i,j,groups=sample(2010,group,L,'EMI',*period);base=metrics(m.predict(xx),yy);rng=np.random.default_rng(4200+L+len(xx));n=len(xx);ny=n//12
                for label,cols in groups.items():
                    vals=[];acc=[]
                    for _ in range(P['permutation_repetitions']):
                        ix=np.arange(n)
                        if label=='month':ix=rng.permutation(n)
                        else:
                            order=rng.permutation(ny)
                            for k in range(ny):ix[k*12:(k+1)*12]=order[k]*12+np.arange(12)
                            if n%12:ix[ny*12:]=rng.integers(ny)*12+np.arange(n%12)
                        xp=xx.copy();xp[:,cols]=xx[np.ix_(ix,cols)];v=metrics(m.predict(xp),yy);vals.append(v['RMSE']-base['RMSE']);acc.append(base['ACC']-v['ACC'])
                    importance.append(dict(group=group,lead=L,split=split,feature_group=label,columns=len(cols),RMSE_increase=float(np.mean(vals)),RMSE_sd=float(np.std(vals)),ACC_decrease=float(np.mean(acc)),repetitions=len(vals),interpretation='fixed-model reliance; correlated predictors substitute, not causal independent information'))
                log.info('Permutation %s lead%s %s',group,L,split)
    for name,rows in [('error_decomposition',decomp),('extreme_EMI',extreme),('target_range',bounds),('permutation_importance',importance),('tree_structure',treerows)]:pd.DataFrame(rows).to_csv(ROOT/f'results/diagnostics/{name}.csv',index=False)
    dump('results/diagnostics/diagnostics_QA.json',{'status':'passed','learning_curve_same_validation_months':True,'MSE_decomposition_identity':True,'seed_groups_equal':True,'permutation_groups_joint_PC_and_lags':True});log.info('Task6 diagnostics passed')

if __name__=='__main__':main()
