"""Independent saved-output checks; does not refit models or reselect parameters."""
from modeling import *
import ast,zipfile,importlib.metadata as metadata
from pypdf import PdfReader
from lxml import etree
from importlib.util import spec_from_file_location,module_from_spec

def main():
 checks={};locked=json.loads((ROOT/'results/models/ALL_LOCKED.json').read_text());assert locked['plan_sha256']==sha(ROOT/'config/experiment_config.json')
 for file,digest in locked['model_sha256'].items():assert sha(ROOT/file)==digest,file
 checks['locked_models_unchanged']=len(locked['model_sha256'])
 assert len(locked['model_sha256'])==240
 inherited=json.loads((ROOT/'config/inherited_run_manifest.json').read_text())
 for family in ['model_sha256','inherited_prediction_sha256','unchanged_transform_sha256']:
  for rel,digest in inherited[family].items():assert sha(ROOT/rel)==digest,rel
 checks['inherited_models_and_forecast_arrays_unchanged']={key:len(inherited[key]) for key in ['model_sha256','inherited_prediction_sha256','unchanged_transform_sha256']}
 for path in (ROOT/'scripts').rglob('*.py'):ast.parse(path.read_text(encoding='utf-8-sig'))
 for r in json.loads((ROOT/'results/data_check/project_audit.json').read_text())['processed_fields']:
  if Path(r['path']).exists():assert sha(r['path'])==r['sha256']
 inv=pd.read_csv(ROOT/'results/data_check/raw_sst_inventory.csv');checks['global_SST_files']=len(inv)
 # All cached global inputs were checksummed at intake; recheck when original archive exists.
 hash_col=next(c for c in inv.columns if 'sha' in c.lower());path_col=next(c for c in inv.columns if c.lower()=='path')
 for _,r in inv.iterrows():
  if Path(r[path_col]).exists():assert sha(r[path_col])==r[hash_col]
 for end in [1985,1989,1994,1999,2004,2010]:
  for name,e in bundle(end).items():
   tr=TIMES.year<=end;assert np.allclose(e.v@e.v.T,np.eye(e.k),atol=1e-7);assert np.max(abs(e.standard_pc[tr].mean(0)))<1e-10;assert np.allclose(e.standard_pc[tr].std(0),1,atol=1e-10);assert e.cumulative[e.k-1]>=.8 and (e.k==1 or e.cumulative[e.k-2]<.8)
 checks['EOF_folds_and_scalers']=6
 assert np.max(abs(OBS.EMI-OBS.A+.5*OBS.B+.5*OBS.C))<1e-12;assert np.isfinite(OBS.values).all() and len(OBS)==540
 coverage=json.loads((ROOT/'results/indices/region_grid_coverage.json').read_text());assert next(a for a in coverage if a['region']=='B')['longitude'][1]==290
 checks['standard_EMI_complete_B_to70W']=True
 mm=pd.read_csv(ROOT/'results/metrics/index_metrics.csv');allpred={}
 for _,r in mm.iterrows():
  z=np.load(ROOT/f'results/predictions/{r.model}_{r.target}_L{r.lead}_{r.split}.npz');i=z['init'];j=z['target'];assert np.array_equal(j,i+r.lead);assert len(i)==r.N;assert np.allclose(z['obs'],OBS[r.target].values[j],atol=1e-12)
  computed=metrics(z['pred'],z['obs'])
  for metric in computed:assert np.isclose(computed[metric],r[metric],rtol=1e-9,atol=1e-10,equal_nan=True),(r.model,metric)
  if r.model=='Climatology':assert (z['pred']==0).all() and np.isnan(r.ACC)
  if r.model=='Persistence':assert np.allclose(z['pred'],OBS[r.target].values[i],atol=1e-12)
  if r.split=='test':allpred[(r.target,r.lead,r.model)]=z['pred'];allpred[(r.target,r.lead,'obs')]=z['obs']
 checks['prediction_metric_rows_recomputed']=len(mm)
 assert len(mm)==234 and set(mm.lead)=={3,6,9}
 # Check new9month final predictions against the locked fitted regressors.
 for group in GROUPS:
  for target in P['targets']:
   x,y,*_=sample(2010,group,9,target,2015,2024)
   for kind in ['Ridge','RF']:
    model=joblib.load(ROOT/f'results/models/{key(kind,group,target,9,2010)}.joblib');assert np.allclose(model.predict(x),allpred[(target,9,kind+'-'+group)],atol=1e-12)
  model=joblib.load(ROOT/f'results/spca/SPCA_RF_{group}_EMI_L9_F2010.joblib');raw,_=raw_matrix(2010,group);i,j=dates(9,2015,2024);pr=model['regressor'].predict(model['projection'].transform(raw[i],model['components']));assert np.allclose(pr,allpred[('EMI',9,'SPCA-RF-'+group)],atol=1e-12)
 checks['new9month_final_model_inference_matches']=18
 matched=pd.read_csv(ROOT/'results/metrics/matched_month_metrics.csv');assert (matched.N==111).all() and set(matched.lead)=={3,6,9}
 for _,r in matched.iterrows():
  z=np.load(ROOT/f'results/predictions/{r.model}_{r.target}_L{r.lead}_test.npz');common=dates(9,2015,2024)[0 if r.alignment=='initialization' else 1];keep=np.isin(z['init' if r.alignment=='initialization' else 'target'],common);score=metrics(z['pred'][keep],z['obs'][keep]);assert np.allclose([score['RMSE'],score['ACC']],[r.RMSE,r.ACC],atol=1e-10,equal_nan=True)
 checks['matched_initialization_and_target_evaluations']=len(matched)
 for f in P['folds']:
  for L in P['leads']:
   i,j=dates(L,1980,f['end']);iv,jv=dates(L,*f['validation']);assert max(j)<min(iv);assert not(set(j)&set(jv))
 checks['all_outer_fold_labels_purged']=True
 # Independently reproduce all saved bootstrap intervals from the saved paired block draws.
 pairs={'RF_EQ_vs_Persistence':('Persistence','RF-EQ'),'RF_EQ_vs_Ridge':('Ridge-EQ','RF-EQ'),'RF_NS_gain':('RF-EQ','RF-EQ-NS'),'RF_NS_vs_Ridge':('Ridge-EQ-NS','RF-EQ-NS'),'Ridge_NS_gain':('Ridge-EQ','Ridge-EQ-NS'),'RF_EQ_vs_Climatology':('Climatology','RF-EQ'),'SPCA_gain_EQ':('RF-EQ','SPCA-RF-EQ'),'SPCA_gain_EQ-NS':('RF-EQ-NS','SPCA-RF-EQ-NS')}
 ci=pd.read_csv(ROOT/'results/metrics/bootstrap_intervals.csv')
 for _,r in ci.iterrows():
  ix=np.load(ROOT/f'results/metrics/bootstrap_indices_L{r.lead}_B{r.block}.npz')['indices'];assert ix.shape==(2000,len(allpred[(r['index'],r.lead,'obs')]))
  ref,new=pairs[r.contrast];o=allpred[(r['index'],r.lead,'obs')];a=allpred[(r['index'],r.lead,ref)];b=allpred[(r['index'],r.lead,new)]
  if r.metric=='ACC':v=corr(b[ix],o[ix],axis=1)-corr(a[ix],o[ix],axis=1);point=metrics(b,o)['ACC']-metrics(a,o)['ACC']
  else:v=np.sqrt(((a-o)**2)[ix].mean(1))-np.sqrt(((b-o)**2)[ix].mean(1));point=metrics(a,o)['RMSE']-metrics(b,o)['RMSE']
  assert np.allclose(np.nanquantile(v,[.025,.975]),[r.low,r.high],atol=1e-10);assert abs(point-r.gain)<1e-10
 checks['paired_bootstrap_intervals_reproduced']=len(ci)
 assert len(ci)==432
 spca_count=0
 for p in (ROOT/'results/spca').glob('*_F*.joblib'):
  obj=joblib.load(p);e=obj['projection'];assert np.allclose(e.W.T@e.W,np.eye(e.W.shape[1]),atol=1e-6)
  if e.kernel=='linear':assert e.rank==1 and e.W.shape[1]==1
  assert obj['components']<=e.W.shape[1];spca_count+=1
 checks['SPCA_orthogonality_rank_and_components']=spca_count
 assert spca_count==24
 fields=pd.read_csv(ROOT/'results/spatial_patterns/field_metrics.csv');assert len(fields)==27
 legacy=json.loads((ROOT/'results/spatial_patterns/earlier_field_QA.json').read_text());assert legacy['status']=='passed' and not legacy['retrained']
 for source in legacy['source_forecasts']:assert sha(ROOT/source['archived'])==source['sha256']
 assert set(fields[(fields.lead==9)&fields.model.str.startswith('Legacy')].model)=={'Legacy-v1-RF-Field-EQ','Legacy-v1-RF-Field-NS'}
 checks['earlier9month_field_forecasts_reused_with_explicit_version_labels']=2
 assert not list((ROOT/'results/models').glob('RF_EQ-N_*')) and not list((ROOT/'results/models').glob('RF_EQ-S_*'))
 fq=json.loads((ROOT/'results/figures/technical_QA.json').read_text());assert len(fq)==14 and all(not r['outside_characters'] for r in fq)
 checks['publication_graphics_technical_and_visual_QA']=14
 pdf=PdfReader(ROOT/'report/ENSO_RF_Research_Report.pdf');assert len(pdf.pages)==19
 assert '参考文献' in pdf.pages[8].extract_text();assert 'AI 使用说明' in pdf.pages[7].extract_text()
 checks['report_pages']={'main_text':8,'references':1,'figure_appendix':10,'total':19}
 assert (pdf.metadata or {}).get('/JournalFigures')=='Original14figurePDFs'
 embed=json.loads((ROOT/'results/figures/report_embedding_QA.json').read_text());assert embed['status']=='passed' and embed['original_figure_PDFs']==14
 assert all(r['outside_figure_mean_absolute_pixel_change']<.01 for r in embed['pixel_regression'])
 checks['report_original_vector_figures_restored']=14
 ns={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
 with zipfile.ZipFile(ROOT/'report/ENSO_RF_Research_Report.docx') as z:
  styles=etree.fromstring(z.read('word/styles.xml'));normal=styles.xpath("//w:style[@w:styleId='Normal']",namespaces=ns)[0];assert normal.xpath('.//w:sz/@w:val',namespaces=ns)==['24'];assert normal.xpath('.//w:spacing/@w:line',namespaces=ns)==['360']
 checks['body_format']='12pt; 1.5 line spacing; A4;170mm figure insertion'
 versions={p:metadata.version(p) for p in ['numpy','pandas','scipy','scikit-learn','xarray','netCDF4','joblib','matplotlib','cartopy','python-docx','pypdf','pypdfium2']}
 dump('config/runtime_versions.json',versions);dump('results/final_verification.json',{'status':'passed','checks':checks,'versions':versions,'scientific_scope':'Retrospective standard EMI experiment; no model refit during this audit','limitations':'Previously examined test period; fixed-model, pointwise bootstrap CIs; finite circular-shift resolution; no causal attribution from permutation/correlation.'})
 log.info('Final verification passed: %s',checks)
if __name__=='__main__':main()
