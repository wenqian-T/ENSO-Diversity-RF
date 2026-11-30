"""Task 1: inventory and read-only audit before any new index experiment."""
from common import *
import netCDF4

def main():
    items=[]
    for folder in [LEGACY,PREVIOUS]:
        for p in folder.rglob('*'):
            if p.is_file() and '__pycache__' not in p.parts:items.append(dict(project=folder.name,path=str(p.relative_to(folder)),bytes=p.stat().st_size))
    pd.DataFrame(items).to_csv(ROOT/'results/data_check/project_inventory.csv',index=False)
    rows=[]
    metadata=json.loads((LEGACY/'data/metadata/data_check.json').read_text())
    for name in ['eq_sst','eq_taux','eq_d20','north','south','target']:
        path=LEGACY/f'data/processed/{name}.nc';a=xr.open_dataarray(path).load();values=a.values;tm=pd.DatetimeIndex(a.time.values)
        row=dict(variable=name,path=str(path),sha256=sha(path),shape=list(a.shape),time_start=str(tm[0]),time_end=str(tm[-1]),continuous=tm.equals(TIMES),lat_min=float(a.lat.min()),lat_max=float(a.lat.max()),lon_min=float(a.lon.min()),lon_max=float(a.lon.max()),NaN=int(np.isnan(values).sum()),Inf=int(np.isinf(values).sum()),units_from_source=next(r['units'] for r in metadata if r['variable']==name),climatology='1981-2010 monthly means removed',linear_trend_removed=False)
        assert row['continuous'] and row['Inf']==0;rows.append(row);a.close()
    raw=[]
    for t in TIMES:
        p=LEGACY/f'data/raw/sst/{t:%Y%m}.nc';assert p.exists()
        with netCDF4.Dataset(p) as ds:
            lat=np.asarray(ds.variables['lat'][:]);lon=np.asarray(ds.variables['lon'][:]);unit=ds.variables['sst'].units;stamp=netCDF4.num2date(ds.variables['time'][0],ds.variables['time'].units)
            assert (stamp.year,stamp.month)==(t.year,t.month);assert lat.min()<=-40 and lat.max()>=40 and lon.min()<=120 and lon.max()>=290
            raw.append(dict(month=t.strftime('%Y-%m'),path=str(p),bytes=p.stat().st_size,sha256=sha(p),units=unit,lat=len(lat),lon=len(lon)))
    pd.DataFrame(raw).to_csv(ROOT/'results/data_check/raw_sst_inventory.csv',index=False)
    audit={'status':'passed','existing_files':len(items),'processed_fields':rows,'raw_global_ERSST_months':len(raw),'raw_global_bytes':sum(r['bytes'] for r in raw),'EMI_full_coverage':True,'EOF_area_metric':'cos(latitude), implemented by sqrt(cos(latitude)) multiplying anomaly matrix','previous_PC_standardization':'No PC whitening in previous field models; new per-fold PC standardization required.','coordinate_alignment':'Times match. SST and GODAS grids differ intentionally; keep separate grids and concatenate features by time, do not align spatially.','reuse':['540 complete global ERSST files','equatorial GODAS anomaly fields and source climatology','validated D20 derivation and missing-data policy','old RF-Field predictions as retrospective auxiliary comparison only'],'new_work':['full standard EMI from A/B/C boxes, B extends to 70W','north10-40N and south10-40S wider SST domains','new training cutoffs1994/1999/2004/2010 and nested-only hyperparameter selection','single-output EMI and three independent Nino index forecasts','fold-local raw-field linear/RBF HSIC-SPCA','Kendall lag maps with autocorrelation-aware nulls and spatial FDR','index-driven SST pattern reconstruction','12 new journal-style figures and DOCX/Markdown/XLSX'],'prior_test_awareness':'2015-2024 was inspected previously; this is a revised retrospective holdout evaluation, not a new researcher-blind test.','old_source_files_modified':False}
    dump('results/data_check/project_audit.json',audit)
    text=f'''# 项目与数据检查报告

已检查原始研究目录及上一版复核目录，共 {len(items)} 个文件。完整 ERSSTv5 原始月文件 540 个，共 {sum(r['bytes'] for r in raw)/1e6:.1f} MB，全球经纬范围足够覆盖标准 EMI 的全部 A、B、C 区以及本次扩展副热带区域。无需重新下载。

六套既有异常场时间均为连续的 1980—2024 年月序列，没有 Inf；存在陆地及无 D20 交点对应的 NaN，不能直接当作零。各场原生网格不同是产品属性，不能把坐标差异当作时间错位。基准为 1981—2010 年，保留长期趋势。原 EOF 的面积内积为 cosφ；PC 未白化。

本次与旧版的核心差异是：以 EMI 为核心单输出目标；完整 EMI 东部 B 区扩展到 70°W；副热带改为 10—40°纬带；赤道各变量按 80%方差取模态；采用任务书四个时间折；新增折内线性/RBF HSIC-SPCA、学习曲线、Kendall、指数驱动空间重建与期刊制图。旧版空间场性能数值不可直接移作 EMI 结果。

处理方案：沿用原始文件路径与 GODAS 处理结果；只读取既有全球 SST，生成新区域及标准 EMI。输入和监督变换均逐折训练；保持原文件不变。资料覆盖完整，不需要改变年份或核心矩阵。NaN 以训练海洋掩膜和训练均值处理，目标指数使用真实海洋有效格点。所有分段及其超参数验证均按时间顺序。

2015—2024 年已在前次研究中查看，本次将如实标注为既有留出期的回顾复评。完整文件清单、坐标、单位、NaN 数和 SHA256 见同目录 CSV/JSON。
'''
    (ROOT/'results/data_check/项目与数据检查报告.md').write_text(text,encoding='utf-8');log.info('Task1 passed: %s existing files, 540 global SST months, no new downloads needed',len(items))
if __name__=='__main__':main()
