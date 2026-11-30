import fs from 'node:fs/promises';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import { Workbook, SpreadsheetFile } from '@oai/artifact-tool';
const root=path.resolve(process.argv[2] ?? path.join(path.dirname(fileURLToPath(import.meta.url)),'..')), qa=path.resolve(process.argv[3] ?? path.join(root,'logs/excel_QA'));
await fs.mkdir(qa,{recursive:true});
const data=JSON.parse(await fs.readFile(path.join(root,'report/workbook_data.json'),'utf8'));
const wb=Workbook.create(), summary=wb.worksheets.add('Summary');
for(const name of Object.keys(data.sheets)) wb.worksheets.add(name);
const col=i=>{let s='';for(i++;i;i=Math.floor((i-1)/26))s=String.fromCharCode(65+(i-1)%26)+s;return s;};
for(const [name,tab] of Object.entries(data.sheets)){
 const s=wb.worksheets.getItem(name), n=tab.rows.length+1, m=tab.headers.length;
 const vals=tab.rows.map(row=>row.map((x,i)=>tab.headers[i]==='time'&&typeof x==='string'?new Date(x):x));
 s.getRange(`A1:${col(m-1)}${n}`).values=[tab.headers,...vals];
 s.getRange(`A1:${col(m-1)}${n}`).format.font={name:'Arial',size:10};
 s.getRange(`A1:${col(m-1)}${n}`).format.rowHeight=17;
 s.getRange(`A1:${col(m-1)}1`).format.fill='#17365D';
 s.getRange(`A1:${col(m-1)}1`).format.font={name:'Arial',size:10,bold:true,color:'#FFFFFF'};
 s.getRange(`A1:${col(m-1)}1`).format.wrapText=true;s.getRange(`A1:${col(m-1)}1`).format.rowHeight=32;
 for(let i=0;i<m;i++){
  const h=tab.headers[i];s.getRange(`${col(i)}:${col(i)}`).format.columnWidth= i===0?29:17;
  if(['model','contrast','Model','params','feature_group','Definition_or_source'].includes(h))s.getRange(`${col(i)}:${col(i)}`).format.columnWidth=h==='Definition_or_source'?115:31;
  if(['ACC','RMSE','MAE','Bias','StdRatio','PredStd','ObsStd','Slope','gain','low','high','RMSE_increase','RMSE_sd','ACC_decrease','Inner_CV_RMSE_C','PCC'].includes(h))s.getRange(`${col(i)}2:${col(i)}${n}`).setNumberFormat('0.000');
  if(h==='time')s.getRange(`${col(i)}2:${col(i)}${n}`).setNumberFormat('yyyy-mm-dd');
 }
 if(name==='Definitions'){s.getRange(`B2:B${n}`).format.wrapText=true;s.getRange(`A2:B${n}`).format.rowHeight=44;}
 s.showGridLines=false;s.freezePanes.freezeRows(1);s.tabColor='#567C9D';
}

summary.showGridLines=false;summary.tabColor='#009E73';
summary.getRange('A1:I52').format.font={name:'Arial',size:11};summary.getRange('A1:I52').format.rowHeight=23;
summary.getRange('A1:I2').merge();summary.getRange('A1').values=[['ENSO Modoki Index | lead3,6,9months']];summary.getRange('A1:I2').format.fill='#17365D';summary.getRange('A1').format.font={name:'Arial',size:16,bold:true,color:'#FFFFFF'};
summary.getRange('A3:I3').merge();summary.getRange('A3').values=[['Test:2015–2024;3/6months inherited unchanged;9months newly trained; no test tuning.']];
summary.getRange('A5:I5').values=[['Method','Lead (mo)','N','ACC','RMSE (°C)','Bias (°C)','SD ratio','Slope','Test status']];
const leads=[3,6,9],methods=['Climatology','Persistence','Ridge-EQ','RF-EQ','Ridge-EQ-NS','RF-EQ-NS','SPCA-RF-EQ','SPCA-RF-EQ-NS'];
const index=data.sheets.Index_Metrics,idx=(model,L)=>index.rows.findIndex(r=>r[0]===model&&r[1]==='EMI'&&r[2]===L&&r[3]==='test')+2;
const summaryRows={};let r=6;
for(const L of leads)for(const name of methods){
 const src=idx(name,L);if(src<2)throw new Error('Missing result');summaryRows[name+'_'+L]=r;
 summary.getRange(`A${r}:C${r}`).values=[[name,L,index.rows[src-2][4]]];
 for(const [dst,source] of [['D','F'],['E','G'],['F','I'],['G','J'],['H','M']]){
  if(name==='Climatology'&&dst==='D')summary.getRange(`D${r}`).values=[['NA']];
  else summary.getRange(`${dst}${r}`).formulas=[[`=Index_Metrics!${source}${src}`]];
 }
 summary.getRange(`I${r}`).values=[['Retrospective']];r++;
}
const header=r+2;
summary.getRange(`A${header}:I${header}`).values=[['Paired contrast','Lead (mo)','ΔACC','Low95%','High95%','ΔRMSE (°C)','Low95%','High95%','Block (mo)']];
const bt=data.sheets.Bootstrap;let gr=header+1;
for(const [contrast,newm,ref] of [['RF_NS_gain','RF-EQ-NS','RF-EQ'],['SPCA_gain_EQ-NS','SPCA-RF-EQ-NS','RF-EQ-NS']])for(const L of leads){
 const match=bt.rows.filter(a=>a[0]==='EMI'&&a[1]===L&&a[2]===12);const ac=match.find(a=>a[3]===contrast&&a[4]==='ACC'),rm=match.find(a=>a[3]===contrast&&a[4]==='RMSE');if(!ac||!rm)throw new Error('Missing CI');
 const anew=summaryRows[newm+'_'+L],aref=summaryRows[ref+'_'+L];summary.getRange(`A${gr}:B${gr}`).values=[[contrast,L]];summary.getRange(`C${gr}`).formulas=[[`=D${anew}-D${aref}`]];summary.getRange(`F${gr}`).formulas=[[`=E${aref}-E${anew}`]];summary.getRange(`D${gr}:E${gr}`).values=[[ac[6],ac[7]]];summary.getRange(`G${gr}:I${gr}`).values=[[rm[6],rm[7],12]];gr++;
}
const notes=[
 'Positive gains mean improvement. Paired moving-block bootstrap2000; primary block12months, sensitivity6/24. CIs are pointwise and fixed-model.',
 'Climatology ACC is undefined.3/6month models, EOFs and prediction arrays retain their original hashes; only9month models are new.',
 'Nine-month RF-EQ /RF-EQ-NS RMSE:0.486 /0.457°C; corresponding climatology:0.449°C. Relative model ranking is not absolute skill.',
 'Joint subtropical RF gains have CIs including zero at all3leads. Do not infer improvement from ACC alone.',
 'Matched_Months also compares identical111target months (October2015–December2024) and identical initialization months across3leads.',
 'SPCA uses training-only raw-grid HSIC; final RBF target kernels retain2components at3/6months and5at9months. No Kendall feature mask.',
 'Index-to-SST uses train-only OLS. V2 direct-field archives have3/6months; earlierV1 lead9 is separately labelled, auxiliary only.',
 'Previously examined2015–2024 period; no new researcher-blind test. Read the report, README and frozen configuration for limitations.'
];for(let i=0;i<notes.length;i++){const row=gr+2+i;summary.getRange(`A${row}:I${row}`).merge();summary.getRange(`A${row}`).values=[[notes[i]]];summary.getRange(`A${row}:I${row}`).format.wrapText=true;summary.getRange(`A${row}:I${row}`).format.rowHeight=32;}
summary.getRange('A:A').format.columnWidth=29;summary.getRange('B:C').format.columnWidth=13;summary.getRange('D:H').format.columnWidth=14;summary.getRange('I:I').format.columnWidth=21;
for(const range of ['A5:I5',`A${header}:I${header}`]){summary.getRange(range).format.fill='#17365D';summary.getRange(range).format.font={name:'Arial',size:10,bold:true,color:'#FFFFFF'};summary.getRange(range).format.rowHeight=32;summary.getRange(range).format.wrapText=true;}
summary.getRange(`D6:H${r-1}`).setNumberFormat('0.000');summary.getRange(`C${header+1}:H${gr-1}`).setNumberFormat('+0.000;-0.000;0.000');summary.getRange(`A${header+1}:I${gr-1}`).format.fill='#E9F3EF';summary.freezePanes.freezeRows(5);wb.recalculate();
const input=wb.worksheets.getItem('Index_Metrics').getRange(`G${idx('RF-EQ-NS',9)}`),old=input.values[0][0],checkCell=`F${header+3}`,before=summary.getRange(checkCell).values[0][0];
input.values=[[old+.1]];wb.recalculate();const after=summary.getRange(checkCell).values[0][0];if(Math.abs(after-(before-.1))>1e-10)throw new Error('Dependency check failed');input.values=[[old]];wb.recalculate();
await fs.writeFile(path.join(qa,'formula_check.json'),JSON.stringify({lead:9,source_change:.1,before,after,restored:summary.getRange(checkCell).values[0][0]},null,2));
await fs.writeFile(path.join(qa,'inspection.txt'),(await wb.inspect({kind:'region',sheetId:'Summary',range:`A5:I${gr-1}`,maxChars:16000,tableMaxRows:40,tableMaxCols:9})).ndjson);
await fs.writeFile(path.join(qa,'formula_errors.txt'),(await wb.inspect({kind:'match',searchTerm:'#REF!|#DIV/0!|#VALUE!|#NAME\\?|#NUM!',options:{useRegex:true,maxResults:30},maxChars:3000})).ndjson);
for(const name of ['Summary',...Object.keys(data.sheets)]){
 const range=name==='Summary'?`A1:I${gr-1}`:name==='Definitions'?'A1:B6':'A1:H9';const png=await wb.render({sheetName:name,range,scale:1,format:'png'});await fs.writeFile(path.join(qa,name+'.png'),new Uint8Array(await png.arrayBuffer()));
}
await (await SpreadsheetFile.exportXlsx(wb)).save(path.join(root,'report/experiment_summary.xlsx'));console.log('Exported14sheets, all3leads, checked source change and formula restoration.');
