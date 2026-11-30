"""Typed result matrices for the Excel summary; no analytical results fabricated in authoring."""
from modeling import *
import math

def table(path,front=None):
    df=pd.read_csv(ROOT/path)
    if front:df=df[[c for c in front if c in df]+[c for c in df if c not in front]]
    return {'headers':df.columns.tolist(),'rows':json.loads(df.to_json(orient='values',double_precision=15)),'source':path}

def main():
    sheets={
        'Index_Metrics':table('results/metrics/index_metrics.csv',['model','target','lead','split','N','ACC','RMSE','MAE','Bias','StdRatio','PredStd','ObsStd','Slope']),
        'Bootstrap':table('results/metrics/bootstrap_intervals.csv',['index','lead','block','contrast','metric','gain','low','high']),
        'CV_Folds':table('results/metrics/fold_metrics.csv',['model','kind','group','target','lead','train_end','split','N','ACC','RMSE','Bias','StdRatio']),
        'SPCA_CV':table('results/spca/selection_scores.csv',['model','inner_end','kernel','components','effective_rank','bandwidth','N','ACC','RMSE']),
        'Learning':table('results/diagnostics/learning_curve.csv',['kind','group','lead','train_end','train_N','features','feature_sample_ratio','N','ACC','RMSE']),
        'Seed_Stability':table('results/diagnostics/seed_stability.csv',['group','lead','split','seed','N','ACC','RMSE','Bias','StdRatio']),
        'Patterns':table('results/spatial_patterns/field_metrics.csv'),
        'Observed_Indices':table('results/indices/observed_indices.csv'),
        'Permutation':table('results/diagnostics/permutation_importance.csv',['group','lead','split','feature_group','columns','RMSE_increase','RMSE_sd','ACC_decrease']),
        'Matched_Months':table('results/metrics/matched_month_metrics.csv',['model','target','lead','alignment','N','ACC','RMSE','Bias','StdRatio']),
        'Seasonal':table('results/diagnostics/seasonal_metrics.csv'),
    }
    modelrows=[]
    for path in (ROOT/'results/models').glob('*_F2010.json'):
        d=json.loads(path.read_text());p=d['params'];modelrows.append([d['name'],d['target'],d['group'],d['lead'],d['features'],d['samples'],d['trees'],p.get('max_depth','NA') if p.get('max_depth','NA') is not None else 'None',p.get('min_samples_leaf'),p.get('min_samples_split'),p.get('max_features'),p.get('alpha'),d['training_CV_RMSE']])
    sheets['Model_Parameters']={'headers':['Model','Target','Group','Lead_months','Features','Training_samples','Trees','Max_depth','Min_leaf','Min_split','Max_features','Ridge_alpha','Inner_CV_RMSE_C'],'rows':modelrows,'source':'results/models/*F2010.json'}
    definitions=[['Study','Direct standard EMI forecasting; independent Nino3/Nino4/Nino3.4 models; no single-hemisphere RF experiments.'],['EMI','A -0.5 B -0.5 C; A10S-10N165E-140W; B15S-5N110W-70W; C10S-20N125E-145E.'],['Source_SST','NOAA ERSSTv5 https://www.ncei.noaa.gov/pub/data/cmb/ersst/v5/netcdf/'],['Source_GODAS','NOAA CPC GODAS https://ftp.cpc.ncep.noaa.gov/godas/monthly/'],['Climatology','1981-2010 monthly means for final1980-2010 fit; inner folds use their own training monthly means; trends retained.'],['Chronology','1980-1994 /1995-1999;1980-1999 /2000-2004;1980-2004 /2005-2010;1980-2010 /2011-2014. Hyperparameters selected by earlier inner validation only.'],['Retrospective_test','2015-2024 already inspected in previous project; not a new researcher-blind test.'],['Metrics','ACC=Pearson time correlation; RMSE and Bias in degreesC; amplitude ratio=predicted SD /observed SD; slope=regression of prediction on observation.'],['Climatology_ACC','Undefined for constant zero; NA in summary and blank source cell, never interpreted as zero correlation.'],['Gain','DeltaACC=new-reference; DeltaRMSE=reference-new. Positive means improvement.'],['Uncertainty','Paired moving-block bootstrap2000; primary block12months, sensitivity6/24;95% pointwise percentile CI, fixed fitted models.'],['SPCA','Raw-grid linear-input HSIC projection; linear or RBF target kernel; training-only median bandwidth. Linear target kernel has rank1.'],['Kendall','Training-only tau-b,199 circular shifts, primary BY-FDR across all input grids; limited p-value resolution0.005; no grid passes primary BY.'],['Pattern','Train-only OLS on intercept,Nino3,Nino4,EMI. Observed-index diagnostic is NOT a forecast; legacy RF-Field has a different task/configuration.'],['Graphics','AGU-style170mm,Arial8pt,600dpiPNG,embedded-font vectorPDF,small-letter panels. https://www.agu.org/publications/authors/journals/text-graphics-requirements'],['Reproduction','See README and config/experiment_config.json; scientific metrics are Python outputs, Excel summary cells link to these tables.']]
    sheets['Definitions']={'headers':['Item','Definition_or_source'],'rows':definitions,'source':'config/experiment_config.json and official product/journal pages'}
    dump('report/workbook_data.json',{'sheets':sheets,'units':'degree_C unless otherwise specified','primary_index':'EMI'})
    mm=pd.read_csv(ROOT/'results/metrics/index_metrics.csv');primary=mm[(mm.target=='EMI')&(mm.split=='test')];dump('report/key_results.json',json.loads(primary.to_json(orient='records')));log.info('Excel input matrices prepared for %s data sheets',len(sheets))

if __name__=='__main__':main()
