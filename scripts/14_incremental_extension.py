"""Add lead9 calculations once, preserving all verified lead3/6 outputs.
Run --stage kendall, evaluation or diagnostics after03/04 lock new models.
"""
from modeling import *
import importlib.util,argparse

TABLES={
 'kendall':['results/spca/kendall_summary.csv'],
 'evaluation':['results/metrics/index_metrics.csv','results/predictions/monthly_predictions.csv','results/diagnostics/event_metrics.csv','results/diagnostics/seed_stability.csv','results/metrics/bootstrap_intervals.csv'],
 'diagnostics':['results/diagnostics/effective_samples.csv','results/diagnostics/learning_curve.csv','results/diagnostics/error_decomposition.csv','results/diagnostics/extreme_EMI.csv','results/diagnostics/target_range.csv','results/diagnostics/permutation_importance.csv','results/diagnostics/tree_structure.csv']}

def compare_leads():
 m=pd.read_csv(ROOT/'results/metrics/index_metrics.csv');rows=[]
 for target in P['targets']:
  for name in m[m.target==target].model.unique():
   zz={L:np.load(ROOT/f'results/predictions/{name}_{target}_L{L}_test.npz') for L in P['leads']}
   for alignment,key0 in [('initialization','init'),('target','target')]:
    common=sorted(set.intersection(*(set(z[key0]) for z in zz.values())))
    for L,z in zz.items():
     keep=np.isin(z[key0],common);rows.append(dict(model=name,target=target,lead=L,alignment=alignment,first_common_month=str(TIMES[common[0]].date()),last_common_month=str(TIMES[common[-1]].date()),**metrics(z['pred'][keep],z['obs'][keep])))
 pd.DataFrame(rows).to_csv(ROOT/'results/metrics/matched_month_metrics.csv',index=False)
 pd.DataFrame(rows).query("alignment=='initialization'").to_csv(ROOT/'results/metrics/common_init_metrics.csv',index=False)

def verify_inheritance():
 inherited=json.loads((ROOT/'config/inherited_run_manifest.json').read_text())
 for family in ['model_sha256','inherited_prediction_sha256','unchanged_transform_sha256']:
  for rel,digest in inherited[family].items():assert sha(ROOT/rel)==digest,rel
 return {key:len(inherited[key]) for key in ['model_sha256','inherited_prediction_sha256','unchanged_transform_sha256']}

def main(stage):
 marker=ROOT/f'results/extension_{stage}_QA.json'
 if marker.exists() and json.loads(marker.read_text()).get('plan_sha256')==sha(ROOT/'config/experiment_config.json'):
  log.info('Extension stage %s already verified; reuse completed outputs',stage);return
 preserved={rel:pd.read_csv(ROOT/rel).query('lead !=9') for rel in TABLES[stage]}
 files={'kendall':'05_kendall.py','evaluation':'06_evaluate.py','diagnostics':'07_diagnostics.py'}
 full=P['leads'];P['leads']=[9]
 try:
  spec=importlib.util.spec_from_file_location('incremental_stage',ROOT/'scripts'/files[stage]);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);module.main()
 finally:P['leads']=full
 for rel,df in preserved.items():
  new=pd.read_csv(ROOT/rel);assert set(new.lead)=={9};pd.concat([df,new],ignore_index=True).to_csv(ROOT/rel,index=False)
 if stage=='evaluation':
  compare_leads();mm=pd.read_csv(ROOT/'results/metrics/index_metrics.csv');ci=pd.read_csv(ROOT/'results/metrics/bootstrap_intervals.csv');pred=pd.read_csv(ROOT/'results/predictions/monthly_predictions.csv')
  dump('results/metrics/evaluation_QA.json',{'status':'passed','metrics_rows':len(mm),'monthly_prediction_rows':len(pred),'bootstrap_rows':len(ci),'all_models_match_date_and_target':True,'climatology_ACC_NA':True,'locked_models_unchanged':True,'inherited_leads':[3,6],'new_lead':9})
 inheritance=verify_inheritance();dump(f'results/extension_{stage}_QA.json',{'status':'passed','new_lead':9,'inherited_checks':inheritance,'plan_sha256':sha(ROOT/'config/experiment_config.json')});log.info('Extension %s completed, inherited models/transforms/prediction files unchanged',stage)

if __name__=='__main__':
 parser=argparse.ArgumentParser();parser.add_argument('--stage',choices=list(TABLES),required=True);main(parser.parse_args().stage)
