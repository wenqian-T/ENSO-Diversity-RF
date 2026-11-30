"""Training-only Kendall tau-b maps and autocorrelation-aware circular-shift nulls."""
from modeling import *
from scipy.stats import kendalltau

def adjust(p,method):
    n=len(p);order=np.argsort(p);rank=np.arange(1,n+1);factor=np.sum(1/rank) if method=='BY' else 1;values=np.minimum.accumulate((p[order]*n*factor/rank)[::-1])[::-1];out=np.empty(n);out[order]=np.minimum(values,1);return out

def main():
    b=bundle(2010);y,_=labels(2010,'EMI');outsummary=[]
    for L in P['leads']:
        i,j=dates(L,1980,2010);yt=y[j];n=len(i);pa,pb=np.triu_indices(n,1);rng=np.random.default_rng(1000+L);shifts=rng.choice(np.arange(1,n),P['kendall']['permutations'],replace=False)
        yroll=np.stack([np.roll(yt,s) for s in shifts]);sy=np.sign(yroll[:,pa]-yroll[:,pb]).astype('float32');sy0=np.sign(yt[pa]-yt[pb]).astype('float32');allp=[];data={}
        for name,e in b.items():
            a=xr.open_dataarray(ROOT/f'data/{name}.nc').load();x=a.values.reshape(540,-1)[i][:,e.mask].astype('float32');assert np.isfinite(x).all();tau=np.empty(x.shape[1]);pv=tau.copy()
            for start in range(0,x.shape[1],64):
                xx=x[:,start:start+64];sx=np.sign(xx[pa]-xx[pb]).astype('float32');num=sy0@sx;den=np.sqrt(np.sum(abs(sx),axis=0)*np.sum(abs(sy0)));tau[start:start+64]=num/den;null=sy@sx;pv[start:start+64]=(1+np.sum(abs(null)>=abs(num)[None,:]-.5,axis=0))/(len(shifts)+1)
            for k in [0,x.shape[1]//2,-1]:assert abs(kendalltau(x[:,k],yt).statistic-tau[k])<1e-7
            data[name]=(tau,pv);allp.append(pv);log.info('Kendall lead%s %s: %s grids',L,name,len(pv))
        qby=adjust(np.concatenate(allp),'BY');qbh=adjust(np.concatenate(allp),'BH');position=0
        for name,e in b.items():
            tau,pv=data[name];by=qby[position:position+len(pv)];bh=qbh[position:position+len(pv)];position+=len(pv)
            ds=xr.Dataset({k:(('lat','lon'),e.full(v[None])[0]) for k,v in [('tau',tau),('p_circular',pv),('q_BY',by),('q_BH',bh)]},coords={'lat':e.lat,'lon':e.lon},attrs={'lead_months':L,'training_only':'1980-2010','permutations':len(shifts),'null':'shared nonzero circular shifts; approximate temporal stationarity','spatial_family':'all five fields together at each lead','selection_use':'diagnostic only, no Kendall threshold used to select predictors','BY_primary':'arbitrary spatial dependence','BH_sensitivity':'requires independence or suitable positive dependence'})
            save_nc(ds,f'results/spca/kendall_{name}_L{L}.nc');outsummary.append(dict(variable=name,lead=L,N=n,grids=len(pv),tau_min=float(tau.min()),tau_max=float(tau.max()),BY_significant=int((by<.05).sum()),BH_significant=int((bh<.05).sum()),min_permutation_p=1/(len(shifts)+1)))
    pd.DataFrame(outsummary).to_csv(ROOT/'results/spca/kendall_summary.csv',index=False);dump('results/spca/kendall_QA.json',{'status':'passed','scipy_tau_b_equivalence':True,'temporal_null':'circular shifts','primary_spatial_correction':'BY-FDR q0.05','null_resolution':1/(P['kendall']['permutations']+1),'used_test_labels':False})
if __name__=='__main__':main()
