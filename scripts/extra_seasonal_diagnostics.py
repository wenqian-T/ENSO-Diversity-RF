"""Post-selection, exploratory target-season scores. Does not tune or retrain a model."""
from modeling import *
def main():
 records=[]
 for name in ['Ridge-EQ','RF-EQ','Ridge-EQ-NS','RF-EQ-NS']:
  for L in P['leads']:
   z=np.load(ROOT/f'results/predictions/{name}_EMI_L{L}_test.npz');months=TIMES[z['target']].month
   for label,mm in [('DJF',[12,1,2]),('MAM',[3,4,5]),('JJA',[6,7,8]),('SON',[9,10,11])]:
    q=np.isin(months,mm);records.append(dict(model=name,lead=L,target_season=label,**metrics(z['pred'][q],z['obs'][q])))
 pd.DataFrame(records).to_csv(ROOT/'results/diagnostics/seasonal_metrics.csv',index=False)
if __name__=='__main__':main()
