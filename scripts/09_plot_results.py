"""Twelve journal-style figures from the real locked EMI experiments."""
from modeling import *
from journal_style import *
from matplotlib.colors import TwoSlopeNorm
from pypdf import PdfReader,PdfWriter

M=pd.read_csv(ROOT/'results/metrics/index_metrics.csv');CI=pd.read_csv(ROOT/'results/metrics/bootstrap_intervals.csv');B=bundle(2010)
METHODS=['Climatology','Persistence','Ridge-EQ','RF-EQ','Ridge-EQ-NS','RF-EQ-NS']
def score(name,L,metric,split='test'):
    return float(M[(M.model==name)&(M.target=='EMI')&(M.lead==L)&(M.split==split)].iloc[0][metric])
def prediction(name,L,split='test',target='EMI'):return np.load(ROOT/f'results/predictions/{name}_{target}_L{L}_{split}.npz')

def regions():
    fig=plt.figure(figsize=(170/25.4,122/25.4),layout='constrained');gs=fig.add_gridspec(2,1,height_ratios=[2.7,1]);ax=fig.add_subplot(gs[0],projection=PACIFIC);map_axis(ax,[120,300,-45,45]);panel(ax,'a','Input domains and EMI regions')
    for name,(south,north,west,east) in P['regions'].items():
        if name not in ['eq_sst','north','south']:continue
        color={'eq_sst':'#333333','north':'#0072B2','south':'#E69F00'}[name];ax.add_patch(Rectangle((west,south),east-west,north-south,fill=False,ec=color,lw=1.1,ls='--' if name=='eq_sst' else '-',transform=PC,zorder=5));ax.text(west+4,north-5,{'eq_sst':'EQ','north':'N','south':'S'}[name],transform=PC,fontsize=9,color=color,fontweight='bold',zorder=6)
    for name,(s,n,w,e) in P['EMI_regions'].items():
        ax.add_patch(Rectangle((w,s),e-w,n-s,fill=False,ec='#b2182b',lw=1,transform=PC,zorder=6));ax.text((w+e)/2,(s+n)/2,name,transform=PC,fontsize=9,color='#b2182b',ha='center',va='center',fontweight='bold',zorder=7)
    a=fig.add_subplot(gs[1]);a.set_axis_off();panel(a,'b','Chronological experimental workflow')
    labels=['Monthly anomalies\n1980-2024\nERSSTv5 + GODAS','Training-only EOF\nor HSIC-SPCA\nThree causal lags','Ridge and RF\nSeparate targets\nLeads 3, 6 and 9 mo','Paired evaluation\nBlock bootstrap\nIndex-to-SST pattern']
    for i,text in enumerate(labels):
        x=.005+i*.252;a.add_patch(Rectangle((x,.15),.236,.7,fill=False,ec='#444444',lw=.8));a.text(x+.118,.50,text,ha='center',va='center',fontsize=8,linespacing=1.4)
        if i<3:a.annotate('',xy=(x+.252,.5),xytext=(x+.236,.5),arrowprops={'arrowstyle':'->','lw':.8})
    save(fig,1,'regions_workflow',['config/experiment_config.json','data/naturalearth/'])

def eof():
    fig=plt.figure(figsize=(170/25.4,145/25.4),layout='constrained');gs=fig.add_gridspec(3,2,height_ratios=[.9,1,1]);axes=[]
    for col,name in enumerate(['north','south']):
        e=B[name];ax=fig.add_subplot(gs[0,col],projection=PACIFIC);field=e.full(e.v[:1]/e.w*e.pc[:372,0].std())[0];h=map_plot(ax,e.lon,e.lat,field,limit=.8);panel(ax,chr(97+col),f'{"Northern" if col==0 else "Southern"} EOF1 ({e.fraction[0]*100:.1f}%)');axes.append(ax)
        ax=fig.add_subplot(gs[1,col]);ax.plot(TIMES,e.standard_pc[:,0],color='#0072B2' if col==0 else '#E69F00');ax.axvline(pd.Timestamp('2011-01-01'),color='k',lw=.6,ls='--');ax.axvline(pd.Timestamp('2015-01-01'),color='k',lw=.6,ls=':');ax.axhline(0,color='#aaaaaa',lw=.5);ax.set(ylabel='PC1 (training SD)',xlabel='Year');panel(ax,chr(99+col),'Standardized PC1')
        ax=fig.add_subplot(gs[2,col]);k=np.arange(1,len(e.cumulative)+1);ax.plot(k[:25],e.cumulative[:25],color='#333333',marker='o',ms=2.5);ax.axhline(.8,color='#777777',ls='--');ax.axvline(e.k,color='#777777',ls=':');ax.set(xlim=(1,25),ylim=(0,1),xlabel='Retained EOF modes',ylabel='Cumulative variance');panel(ax,chr(101+col),f'80% threshold: K = {e.k}')
    colorbar(fig,h,axes,'EOF1 × training PC standard deviation (°C)',extend='both');save(fig,2,'subtropical_EOF',['results/eof/north.nc','results/eof/south.nc'])

def skills():
    fig,axs=figure(180,3,2);xx=np.arange(6)
    for r,metric in enumerate(['ACC','RMSE']):
        for c,L in enumerate(P['leads']):
            ax=axs[c,r];vals=[score(n,L,metric) for n in METHODS];ax.bar(xx,vals,color=[COLORS[n] for n in METHODS],width=.65)
            if metric=='ACC':ax.text(0,.03,'NA',ha='center',fontsize=8);ax.set_ylim(min(-.1,float(M[(M.target=='EMI')&(M.split=='test')].ACC.min())-.05),1)
            else:ax.set_ylim(0,max(M[(M.target=='EMI')&(M.split=='test')].RMSE)*1.08)
            ax.set_xticks(xx,[n.replace('-EQ-NS','\nEQ-NS').replace('-EQ','\nEQ') for n in METHODS],rotation=35,ha='right');ax.set_ylabel('ACC' if metric=='ACC' else 'RMSE (°C)');ax.grid(axis='y',color='#dddddd',lw=.4,zorder=0);panel(ax,chr(97+c*2+r),f'Lead {L} months')
    save(fig,3,'EMI_prediction_skill',['results/metrics/index_metrics.csv'])

def gains():
    fig,axs=figure(100,1,2);positions=np.arange(9);labels=[]
    for L in P['leads']:
        for block in [6,12,24]:labels.append(f'{L} mo / {block}-mo block')
    for ax,measure,letter in zip(axs,['ACC','RMSE'],['a','b']):
        for pos,(L,block) in enumerate((L,b) for L in P['leads'] for b in [6,12,24]):
            a=CI[(CI['index']=='EMI')&(CI.lead==L)&(CI.block==block)&(CI.contrast=='RF_NS_gain')&(CI.metric==measure)].iloc[0];color={3:'#D55E00',6:'#009E73',9:'#0072B2'}[L];ax.plot([a.low,a.high],[pos,pos],color=color,lw=1.5 if block==12 else .8);ax.plot(a.gain,pos,marker='o' if block==12 else 's',color=color,ms=4 if block==12 else 3)
        ax.axvline(0,color='#444444',ls='--',lw=.7);ax.set_yticks(positions,labels);ax.invert_yaxis();ax.set_xlabel('ΔACC' if measure=='ACC' else 'ΔRMSE (°C)');panel(ax,letter,'ACC gain' if measure=='ACC' else 'RMSE gain')
        if measure=='RMSE':ax.tick_params(labelleft=False)
    save(fig,4,'joint_information_gain',['results/metrics/bootstrap_intervals.csv'])

def timeseries():
    fig,axs=figure(155,3,1)
    for ax,L,letter in zip(axs,P['leads'],['a','b','c']):
        z=prediction('RF-EQ',L);tm=TIMES[z['target']];ax.plot(tm,z['obs'],color=COLORS['Observed'],lw=1.2,label='Observed')
        for name in ['Persistence','Ridge-EQ','Ridge-EQ-NS','RF-EQ','RF-EQ-NS']:
            z=prediction(name,L);ax.plot(tm,z['pred'],color=COLORS[name],ls='--' if name.startswith(('Ridge','Persistence')) else '-',label=name)
        for start,end in [('2015-07','2016-05'),('2020-06','2023-03'),('2023-06','2024-05')]:ax.axvspan(pd.Timestamp(start),pd.Timestamp(end),color='#aaaaaa',alpha=.12)
        ax.axhline(0,color='#888888',lw=.5);ax.set(xlim=(tm[0],tm[-1]),ylabel='EMI (°C)',xlabel='Target year');panel(ax,letter,f'Lead {L} months')
    handles,labels=axs[0].get_legend_handles_labels();fig.get_layout_engine().set(rect=(0,0,1,.93));fig.legend(handles,labels,ncol=3,loc='upper center',bbox_to_anchor=(.5,1));save(fig,5,'EMI_time_series',['results/predictions/*EMI*test.npz'])

def amplitude():
    fig,axs=figure(185,3,3)
    for r,name in enumerate(['Ridge-EQ','RF-EQ','RF-EQ-NS']):
        for c,L in enumerate(P['leads']):
            ax=axs[r,c];z=prediction(name,L);p=z['pred'];o=z['obs'];mm=metrics(p,o);ax.scatter(o,p,s=9,alpha=.6,color=COLORS[name],edgecolors='none');ax.plot([-1.4,1.4],[-1.4,1.4],color='#777777',ls='--');intercept=p.mean()-mm['Slope']*o.mean();xs=np.array([-1.4,1.4]);ax.plot(xs,intercept+mm['Slope']*xs,color=COLORS[name],lw=1.1);ax.text(.03,.96,f'slope = {mm["Slope"]:.2f}\nSD ratio = {mm["StdRatio"]:.2f}\nBias = {mm["Bias"]:+.2f} °C',transform=ax.transAxes,va='top',fontsize=8);ax.set(xlim=(-1.4,1.4),ylim=(-1.4,1.4),xlabel='Observed EMI (°C)',ylabel='Predicted EMI (°C)');ax.set_aspect('equal',adjustable='box');panel(ax,chr(97+r*3+c),f'{name}\nLead {L} months')
    save(fig,6,'EMI_amplitude_bias',['results/predictions/*EMI*test.npz','results/metrics/index_metrics.csv'])

def learning():
    df=pd.read_csv(ROOT/'results/diagnostics/learning_curve.csv');fig,axs=figure(85,1,3)
    for ax,L,letter in zip(axs,P['leads'],['a','b','c']):
        for kind in ['Ridge','RF']:
            for group in GROUPS:
                a=df[(df.kind==kind)&(df.group==group)&(df.lead==L)].sort_values('train_N');name=kind+'-'+group;ax.plot(a.train_N,a.RMSE,marker='o' if kind=='RF' else 's',color=COLORS[name],ls='-' if kind=='RF' else '--',label=name)
        ax.set(xlabel='Training months',ylabel='2011-2014 EMI RMSE (°C)');panel(ax,letter,f'Lead {L} months')
    handles,labels=axs[0].get_legend_handles_labels();fig.get_layout_engine().set(rect=(0,0,1,.9));fig.legend(handles,labels,ncol=4,loc='upper center');save(fig,7,'learning_curves',['results/diagnostics/learning_curve.csv'])

def hyperparameters():
    df=pd.read_csv(ROOT/'results/diagnostics/hyperparameter_search.csv');fig,axs=figure(205,4,2)
    settings=[('max_depth',[3,5,8,12,None],['3','5','8','12','None']),('min_samples_leaf',[3,5,10,20,40],['3','5','10','20','40']),('max_features',['sqrt',.5,1.0],['sqrt(p)','0.5','1.0']),('n_estimators',[100,300,500],['100','300','500'])]
    for r,(param,values,labels) in enumerate(settings):
        for c,measure in enumerate(['RMSE','ACC']):
            ax=axs[r,c]
            for group in GROUPS:
                for L in P['leads']:
                    a=df[df.model==key('RF',group,'EMI',L,2010)].copy();a=a[a.stage==('tree_count' if param=='n_estimators' else 'structure')];a['parameter']=a.trees if param=='n_estimators' else a.params.map(lambda s:json.loads(s)[param]);yy=[]
                    for value in values:
                        sub=a[a['parameter'].isna()] if value is None else a[a['parameter']==value];yy.append(float(sub.loc[sub.RMSE.idxmin(),measure]) if len(sub) else np.nan)
                    ax.plot(np.arange(len(values)),yy,marker={3:'o',6:'s',9:'^'}[L],color=COLORS['RF-'+group],ls={3:'-',6:'--',9:':'}[L],label=f'{group}, {L} mo')
            ax.set_xticks(np.arange(len(values)),labels);ax.set(xlabel=param,ylabel='Inner CV RMSE (°C)' if measure=='RMSE' else 'Inner CV ACC');panel(ax,chr(97+r*2+c),param if c==0 else 'Corresponding ACC')
    handles,labels=axs[0,0].get_legend_handles_labels();fig.get_layout_engine().set(rect=(0,0,1,.94));fig.legend(handles,labels,ncol=3,loc='upper center',bbox_to_anchor=(.5,1.0));save(fig,8,'RF_hyperparameter_profiles',['results/diagnostics/hyperparameter_search.csv'])

def importance():
    df=pd.read_csv(ROOT/'results/diagnostics/permutation_importance.csv');fig,axs=figure(82,1,3);names=['eq_sst','eq_taux','eq_d20','north','south'];xx=np.arange(5)
    for ax,L,letter in zip(axs,P['leads'],['a','b','c']):
        a=df[(df.group=='EQ-NS')&(df.lead==L)&(df.split=='test')].set_index('feature_group');ax.bar(xx,a.loc[names,'RMSE_increase'],yerr=a.loc[names,'RMSE_sd'],capsize=2,color=[COLORS['RF-EQ']]*3+[COLORS['RF-EQ-NS']]*2,error_kw={'elinewidth':.7});ax.axhline(0,color='#444444',lw=.7);ax.set_xticks(xx,['EQ SST','Taux','D20','N SST','S SST'],rotation=25,ha='right');ax.set_ylabel('Permutation RMSE increase (°C)' if L==3 else '');panel(ax,letter,f'RF-EQ-NS, lead {L} months')
    save(fig,9,'group_permutation_importance',['results/diagnostics/permutation_importance.csv'])

def spca_loadings(group,L):
    obj=joblib.load(ROOT/f'results/spca/SPCA_RF_{group}_EMI_L{L}_F2010.joblib');out={}
    for name,meta in obj['feature_metadata'].items():
        values=obj['projection'].W[meta['start']:meta['start']+meta['cells'],0];full=np.full(np.prod(meta['shape']),np.nan);indices0=np.flatnonzero(meta['grid_mask'])[meta['good']];full[indices0]=values;out[name]=(meta['lon'],meta['lat'],full.reshape(meta['shape']))
    return out


def compact_geo(ax,lon):
    west,east=float(np.min(lon)),float(np.max(lon));ticks=[v for v in [120,200,280] if west<=v<=east]
    if len(ticks)<3:ticks=[v for v in [160,200,240] if west<=v<=east]
    ax.set_xticks(ticks,crs=PC)

def supervised():
    fig=plt.figure(figsize=(170/25.4,110/25.4),layout='constrained');gs=fig.add_gridspec(3,3,height_ratios=[.65,1,1]);tauaxes=[];waxes=[];load={L:spca_loadings('EQ-NS',L) for L in P['leads']};wlim=max(np.nanmax(abs(load[L][name][2])) for L in P['leads'] for name in ['north','south'])
    for c,L in enumerate(P['leads']):
        ax=fig.add_subplot(gs[0,c],projection=PACIFIC);ds=xr.open_dataset(ROOT/f'results/spca/kendall_eq_sst_L{L}.nc');h=map_plot(ax,ds.lon,ds.lat,ds.tau,limit=.6);compact_geo(ax,ds.lon);panel(ax,chr(97+c),f'Kendall τ, {L} mo');tauaxes.append(ax)
        for r,name in enumerate(['north','south'],1):
            ax=fig.add_subplot(gs[r,c],projection=PACIFIC);lon,lat,v=load[L][name];hh=map_plot(ax,lon,lat,v,limit=wlim);compact_geo(ax,lon);panel(ax,chr(97+r*3+c),f'{name.capitalize()} SPCA1, {L} mo');waxes.append(ax)
    colorbar(fig,h,tauaxes,'Training-only Kendall τ',extend='both');colorbar(fig,hh,waxes,'SPCA1 loading on standardized area-weighted input',extend='both');save(fig,10,'Kendall_SPCA_patterns',['results/spca/kendall_*.nc','results/spca/*F2010.joblib'])
    for kind in ['Kendall','SPCA']:
        fig=plt.figure(figsize=(170/25.4,155/25.4),layout='constrained');gs=fig.add_gridspec(5,3,height_ratios=[.6,.6,.6,1,1]);axes=[];loads={L:spca_loadings('EQ-NS',L) for L in P['leads']};lim=.6 if kind=='Kendall' else max(np.nanmax(abs(t[2])) for ll in loads.values() for t in ll.values())
        for r,name in enumerate(GROUPS['EQ-NS']):
            for c,L in enumerate(P['leads']):
                ax=fig.add_subplot(gs[r,c],projection=PACIFIC)
                if kind=='Kendall':
                    ds=xr.open_dataset(ROOT/f'results/spca/kendall_{name}_L{L}.nc');lon,lat,v=ds.lon,ds.lat,ds.tau
                else:lon,lat,v=loads[L][name]
                h=map_plot(ax,lon,lat,v,limit=lim);compact_geo(ax,lon);panel(ax,chr(97+r*3+c),f'{name}, {L} mo');axes.append(ax)
        colorbar(fig,h,axes,'Kendall τ' if kind=='Kendall' else 'SPCA1 loading',extend='both');prefix='Supplement_S2_Kendall' if kind=='Kendall' else 'Supplement_S3_SPCA';fig.savefig(ROOT/f'results/figures/{prefix}.png',dpi=600);fig.savefig(ROOT/f'results/figures/{prefix}.pdf');plt.close(fig)



def spatial():
    ds=xr.open_dataset(ROOT/'results/spatial_patterns/pattern_predictions.nc');obs=xr.open_dataarray(ROOT/'data/sst_pacific_anomaly.nc').load().sel(lat=slice(-20,20),lon=slice(120,280));models=['Observed','Persistence-Pattern','Ridge-EQ-Pattern','RF-EQ-Pattern','RF-EQ-NS-Pattern'];fig=plt.figure(figsize=(170/25.4,165/25.4),layout='constrained');gs=fig.add_gridspec(5,3);axes=[]
    for r,name in enumerate(models):
        for c,L in enumerate(P['leads']):
            ax=fig.add_subplot(gs[r,c],projection=PACIFIC);valid=pd.Timestamp('2015-11-01');init=valid-pd.DateOffset(months=L);v=obs.sel(time=valid).values if name=='Observed' else ds.SST_prediction.sel(model=name,lead=L,init_time=init).values;h=map_plot(ax,obs.lon,obs.lat,v,limit=3);compact_geo(ax,obs.lon);panel(ax,chr(97+r*3+c),f'{name.replace("-Pattern", "")}, {L} mo');axes.append(ax)
    colorbar(fig,h,axes,'November 2015 SST anomaly (°C)',extend='both');save(fig,11,'index_driven_SST_patterns',['results/spatial_patterns/pattern_predictions.nc','data/sst_pacific_anomaly.nc'])
    skill=xr.open_dataset(ROOT/'results/spatial_patterns/spatial_skill.nc');fm=pd.read_csv(ROOT/'results/spatial_patterns/field_metrics.csv');fig=plt.figure(figsize=(170/25.4,155/25.4),layout='constrained');gs=fig.add_gridspec(4,6,height_ratios=[1,1,1,1.7]);axes=[]
    for r,name in enumerate(['Ridge-EQ-Pattern','RF-EQ-Pattern','RF-EQ-NS-Pattern']):
        for c,L in enumerate(P['leads']):
            ax=fig.add_subplot(gs[r,c*2:(c+1)*2],projection=PACIFIC);v=skill.ACC.sel(model=name,lead=L);h=map_plot(ax,skill.lon,skill.lat,v,limit=1);compact_geo(ax,skill.lon);panel(ax,chr(97+r*3+c),f'{name.replace("-Pattern", "")}, {L} mo');axes.append(ax)
    colorbar(fig,h,axes,'Gridpoint temporal ACC',extend='neither')
    names=['Persistence-Pattern','Ridge-EQ-Pattern','RF-EQ-Pattern','Ridge-EQ-NS-Pattern','RF-EQ-NS-Pattern'];xx=np.arange(5)
    for c,metric in enumerate(['RMSE','PCC']):
        ax=fig.add_subplot(gs[3,c*3:(c+1)*3])
        for j,L in enumerate(P['leads']):
            t=fm[fm.lead==L].set_index('model');ax.bar(xx+(j-1)*.235,t.loc[names,metric],width=.235,color=['#333333','#888888','#cccccc'][j],label=f'{L} mo')
        ax.set_xticks(xx,['Persist.','Ridge-EQ','RF-EQ','Ridge-NS','RF-NS'],rotation=35,ha='right');ax.set_ylabel('Field RMSE (°C)' if metric=='RMSE' else 'Mean spatial PCC');panel(ax,chr(106+c),'Index-driven reconstruction');ax.set_ylim(0,max(fm[fm.model.isin(names)][metric])*1.22);ax.legend(ncol=3,loc='upper left',handlelength=1,columnspacing=.8)
    save(fig,12,'spatial_prediction_skill',['results/spatial_patterns/spatial_skill.nc','results/spatial_patterns/field_metrics.csv'])


def main():
    assert (ROOT/'results/diagnostics/diagnostics_QA.json').exists() and (ROOT/'results/spatial_patterns/spatial_QA.json').exists()
    regions();eof();skills();gains();timeseries();amplitude();learning();hyperparameters();importance();supervised();spatial();style_metadata()
    atlas=PdfWriter()
    for entry in MANIFEST:
        atlas.append(PdfReader(ROOT/f'results/figures/{entry["file"]}.pdf'),outline_item=f'Figure {entry["number"]}: {entry["name"]}')
    atlas.write(ROOT/'report/Journal_Figures_Atlas.pdf');log.info('Twelve AGU-style figures and two full-map supplements exported as600dpi PNG and embedded-font PDF')

if __name__=='__main__':main()
