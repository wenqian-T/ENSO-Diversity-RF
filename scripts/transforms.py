"""Train-only area-metric EOF and high-dimensional exact HSIC-SPCA."""
from common import *
from scipy.linalg import eigh

class EOFTransform:
    def fit(self,a,end,threshold=.8):
        self.lat=a.lat.values;self.lon=a.lon.values;self.shape=a.shape[1:];tr=TIMES.year<=end
        v=a.values.reshape(540,-1).astype('float64')
        self.climate=np.zeros((12,v.shape[1]))
        if end!=2010:
            for m in range(1,13):
                part=v[tr&(TIMES.month==m)];count=np.isfinite(part).sum(0)
                self.climate[m-1]=np.divide(np.nansum(part,axis=0),count,out=np.full(v.shape[1],np.nan),where=count>0)
        v=v-self.climate[TIMES.month-1];self.mask=np.isfinite(v[tr]).all(0)
        x=v[:,self.mask];self.mean=x[tr].mean(0);self.input_missing=int((~np.isfinite(x)).sum());x=np.where(np.isfinite(x),x,self.mean)
        w=np.sqrt(np.cos(np.deg2rad(self.lat)))[:,None]*np.ones((1,len(self.lon)));self.w=w.ravel()[self.mask]
        z=(x[tr]-self.mean)*self.w;g=z@z.T;vals,u=eigh(g,check_finite=False);order=np.argsort(vals)[::-1];vals=vals[order];u=u[:,order];positive=vals>vals[0]*1e-10;vals=vals[positive];u=u[:,positive]
        self.eigenvalues=vals/(len(z)-1);self.fraction=vals/np.sum(z*z);self.cumulative=np.cumsum(self.fraction);self.k=int(np.searchsorted(self.cumulative,threshold)+1)
        self.v=(u[:,:self.k].T@z)/np.sqrt(vals[:self.k])[:,None]
        self.pc=(x-self.mean)*self.w@self.v.T;self.pc_mean=self.pc[tr].mean(0);self.pc_std=self.pc[tr].std(0);self.standard_pc=(self.pc-self.pc_mean)/self.pc_std
        assert np.allclose(self.v@self.v.T,np.eye(self.k),atol=1e-7)
        return self
    def full(self,x):
        out=np.full((len(x),np.prod(self.shape)),np.nan);out[:,self.mask]=x;return out.reshape(len(x),*self.shape)

class HsicSPCA:
    def fit(self,x,y,kernel='linear',max_components=8):
        self.mean=x.mean(0);xc=x-self.mean;yc=(y-y.mean())/y.std();n=len(y)
        if kernel=='linear':
            direction=xc.T@yc;norm=np.linalg.norm(direction);self.W=(direction/norm)[:,None];self.eigenvalues=np.array([norm*norm]);self.bandwidth=None;self.rank=1
        else:
            d=abs(yc[:,None]-yc[None,:]);self.bandwidth=float(np.median(d[d>0]));ky=np.exp(-d*d/(2*self.bandwidth**2));ky=ky-ky.mean(0)[None,:]-ky.mean(1)[:,None]+ky.mean();lam,v=eigh(ky,check_finite=False);keep=lam>lam.max()*1e-10;L=v[:,keep]*np.sqrt(lam[keep])[None,:]
            # Q = X.T H Ky H X = C C.T. Solve its small exact dual,
            # avoiding a p-by-p matrix while retaining raw-grid input directions.
            C=xc.T@L;dual=C.T@C;vals,u=eigh(dual,check_finite=False);order=np.argsort(vals)[::-1];vals=vals[order];u=u[:,order];keep=vals>vals[0]*1e-10;self.rank=int(keep.sum());k=min(max_components,self.rank);self.W=(C@u[:,:k])/np.sqrt(vals[:k])[None,:];self.eigenvalues=vals[:k]
        z=xc@self.W
        for k in range(self.W.shape[1]):
            if float(corr(z[:,k],y))<0:self.W[:,k]*=-1
        self.kernel=kernel;self.zmean=(xc@self.W).mean(0);self.zstd=(xc@self.W).std(0);assert np.allclose(self.W.T@self.W,np.eye(self.W.shape[1]),atol=1e-6)
        return self
    def transform(self,x,k):return (((x-self.mean)@self.W-self.zmean)/self.zstd)[:,:k]
