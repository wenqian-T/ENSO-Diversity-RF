
# 基于随机森林的 ENSO 多样性预测

本项目对应课程报告《基于随机森林的ENSO多样性预测：副热带海温的潜在贡献》。项目使用 1980–2024 年的月度海气资料，比较提前 3、6、9 个月的 EMI 预测，并检验加入南北副热带海温后，指数技巧和热带太平洋 SST 异常重建如何变化。实验配置为 standard_EMI_direct_index_v4_3_6_9months。

## 最终交付

| 文件 | 内容 |
| --- | --- |
| [大气海洋AI大作业-v2.docx](report/submission/大气海洋AI大作业-v2.docx) | 最终课程报告 |
| [附表.docx](report/submission/附表.docx) | 最终附录，含附图 S1 及附表 S1–S3 |
| [正文图 1](report/submission/figures/Fig01_RF_Framework.png) | 随机森林预测与 SST 异常重建框架，直接提取自最终报告的 600 dpi 内嵌 PNG |
| [附图 S1](report/submission/figures/FigS1_Study_Domains.png) | 预测因子和 ENSO 指数的取样范围，直接提取自最终附录的 600 dpi 内嵌 PNG |
| [正文图 2](report/submission/figures/Fig02_EMI_Prediction_Skill.svg) | EMI 预测散点及技巧，Word 内嵌 SVG |
| [正文图 3](report/submission/figures/Fig03_Nov2023_SST_Anomalies.png) | 2023 年 11 月 SST 异常场对比 |
| [正文图 4](report/submission/figures/Fig04_Equatorial_SST_Evolution.svg) | 赤道太平洋 SST 异常的经度–时间演变，Word 内嵌 SVG |
| [正文表 1](report/submission/tables/Table_01_EMI_Train_Test_RMSE.csv) | Word 中的 EMI 训练与测试 RMSE 表 |

正文图 2 展示 EMI 预测对比，图 3 展示 2023 年 11 月的 SST 异常场对比，图 4 展示赤道太平洋 SST 异常的经度–时间演变。正文和附录中的图号以这两份最终 Word 为准。report 目录另保留原实验报告、工作簿和图册，以供追溯。

### 附表可读数据

以下 CSV 按最终《附表.docx》的表号导出，保留原表头、顺序和显示精度。附录的排版以 Word 为准。

| 表号 | 文件 | 内容 |
| --- | --- | --- |
| S1 | [Table_S1_EOF.csv](report/submission/tables/Table_S1_EOF.csv) | 五个预测变量的保留模态、累计解释方差和历史 PC 特征数 |
| S2a | [Table_S2a_Expanding_Window.csv](report/submission/tables/Table_S2a_Expanding_Window.csv) | 训练期内扩展窗交叉验证 |
| S2b | [Table_S2b_Final_Splits.csv](report/submission/tables/Table_S2b_Final_Splits.csv) | 最终训练、验证和测试的样本数 |
| S2c | [Table_S2c_Test_Target_Months.csv](report/submission/tables/Table_S2c_Test_Target_Months.csv) | 三个提前期的测试目标月份 |
| S3a | [Table_S3a_EMI_Hyperparameters.csv](report/submission/tables/Table_S3a_EMI_Hyperparameters.csv) | EMI 主预测模型的参数和内层验证 RMSE |
| S3b | [Table_S3b_Nino3_Nino4_Hyperparameters.csv](report/submission/tables/Table_S3b_Nino3_Nino4_Hyperparameters.csv) | Niño3 和 Niño4 辅助预测模型的参数和内层验证 RMSE |

## 数据与实验流程

- **资料和异常处理。** SST 使用 NOAA ERSSTv5，纬向风应力 τₓ 和 20 ℃ 等温面深度 D₂₀ 使用 NOAA GODAS，共 540 个月。D₂₀ 从位温剖面首次由暖到冷跨越 20 ℃ 的相邻层线性插值得出。最终场以 1981–2010 年历月平均为气候态。更早的交叉验证折按各自训练期资料调整历月气候态，EOF 和标准化也在折内拟合。项目保留长期趋势。月度来源和预处理代码见 [source_archive](source_archive/)。
- **指数。** 观测指数由 ERSSTv5 月度 SST 异常按纬度余弦加权计算。EMI 等于中部 A 区减去东部 B 区和西部 C 区异常各一半。A 为 10°S–10°N、165°E–140°W，B 为 15°S–5°N、110°W–70°W，C 为 10°S–20°N、125°E–145°E。实际入选格点见 [region_grid_coverage.json](results/indices/region_grid_coverage.json)。
- **输入特征。** EQ 使用 5°S–5°N、120°E–80°W 的 SST、τₓ 和 D₂₀。EQ-NS 另加北半球 10°–40°N、120°E–80°W 和南半球 10°–40°S、120°E–70°W 的 SST。每个变量独立进行面积加权 EOF，保留累计解释方差首次达到 80% 的最少模态。最终五个变量分别保留 2、8、3、10、9 个模态。起报月及前两个月的标准化 PC 与两个季节编码组成 EQ 的 41 维和 EQ-NS 的 98 维输入。
- **训练及评价。** 按输入组、指数和提前期分别拟合单输出 RF 和 Ridge。提前 3、6、9 个月均使用直接预报。最终训练期为 1980–2010 年，外层验证为 2011–2014 年，回顾性测试为 2015–2024 年。RF 通过训练期内的扩展窗选参，回归树用有放回抽样训练，森林预测取树预测的平均。气候态、持续性和 Ridge-EQ 是正文中的基线。
- **空间重建。** 在 20°S–20°N、120°E–80°W，使用 1980–2010 年的同月观测 EMI、Niño3 和 Niño4，对各有效海洋格点的 SST 异常拟合含截距的 OLS。预测阶段将三个独立预测指数代入固定系数。Niño3.4 区域平均用于从重建场诊断事件振幅和峰值时间。归档还提供独立的 Niño3.4 模型。
- **版本。** 3、6 个月结果继承自前一版，9 个月模型按同一冻结配置增补。原继承文件和模型的哈希见 [inherited_run_manifest.json](config/inherited_run_manifest.json) 和 [ALL_LOCKED.json](results/models/ALL_LOCKED.json)。旧版直接 SST 场、HSIC-SPCA、Kendall 等属于归档中的辅助实验。

## 正文主结果索引

| 模型 | 提前 3 个月 RMSE（℃） | 提前 6 个月 RMSE（℃） | 提前 9 个月 RMSE（℃） |
| --- | ---: | ---: | ---: |
| 气候态 | 0.443 | 0.444 | 0.449 |
| 持续性 | 0.332 | 0.461 | 0.546 |
| Ridge-EQ | 0.374 | 0.452 | 0.551 |
| RF-EQ | 0.348 | 0.418 | 0.486 |
| RF-EQ-NS | 0.372 | 0.405 | 0.457 |

数值来自 [index_metrics.csv](results/metrics/index_metrics.csv) 中 EMI 的最终测试记录。加入南北副热带 SST 后，三个提前期的 EMI 相关系数点估计均提高。配对移动块 Bootstrap 的三个 RMSE 增益区间均跨零。对应记录见 [bootstrap_intervals.csv](results/metrics/bootstrap_intervals.csv)。测试段曾在前期研究中查看，结果按回顾性测试解读。

| 需要查找 | 归档位置 |
| --- | --- |
| 冻结配置与软件版本 | [experiment_config.json](config/experiment_config.json)、[runtime_versions.json](config/runtime_versions.json)、[requirements.txt](requirements.txt) |
| 输入场、气候态和网格 | [data](data/) |
| 观测指数、EOF 与最终模型参数 | [results/indices](results/indices/)、[results/eof](results/eof/)、[results/models](results/models/) |
| 按月预测、共同月份对比和置信区间 | [results/predictions](results/predictions/)、[results/metrics](results/metrics/) |
| SST 重建场、逐格点回归系数和事件指标 | [results/spatial_patterns](results/spatial_patterns/) |
| 泛化差异、振幅和 MSE 分解 | [results/diagnostics](results/diagnostics/) |
| 环境、继承记录及原实验验收 | [config](config/)、[logs](logs/)、[final_verification.json](results/final_verification.json) |

## 全部图表的生成代码

两份 Word 中的所有图表均可按下表定位。[submission](report/submission/) 保留 Word 内嵌的原图和表格内容。[reproduced](report/reproduced/) 保存从归档数据重新生成的 PNG、PDF 和 CSV。

| 交付图表 | 生成代码或函数 | 归档输入 |
| --- | --- | --- |
| 图 1 随机森林预测与 SST 重建框架 | [generate_submission_figures.py](scripts/generate_submission_figures.py) 的 figure1 | 冻结区域配置、Natural Earth 底图、RF-EQ-Pattern 的提前 3 个月重建场 |
| 图 2 EMI 预测技巧 | 同脚本 figure2 | results/predictions 的 12 个 EMI 测试 NPZ，技巧值与 results/metrics/index_metrics.csv 核对 |
| 图 3 2023 年 11 月 SST 异常 | 同脚本 figure3 | SST 观测异常、pattern_predictions.nc 的 12 个目标月重建场，PCC 与 event_patterns.csv 核对 |
| 图 4 赤道 SST 经度–时间演变 | 同脚本 figure4 | 观测和预测场。按 5°S–5°N 余弦纬度加权沿纬度平均，预报按 valid_time（目标月）对齐 |
| 附图 S1 取样与指数区域 | 同脚本 figure_s1 | 冻结配置中的预测域和 EMI 区，02_prepare_data.py 的 Niño 区，以及 Natural Earth 底图 |
| 正文表 1 | [generate_submission_tables.py](scripts/generate_submission_tables.py) 的 results_table | EMI 在训练和测试期的 index_metrics.csv |
| 附表 S1 | 同脚本 eof_table | EOF 模态与累计方差、区域配置和历史窗长度 |
| 附表 S2a–S2c | 同脚本 sample_tables | 折内样本统计、冻结日期和按月 NPZ 的起报及目标索引 |
| 附表 S3a–S3b | 同脚本 hyperparameter_tables | 27 个最终训练折的模型参数 JSON |

Word 内嵌原图可逐字节提取。重新绘图使用同一批科学数据和最终图的组织方式，版式、字体和等值线呈现可能与 Word 原图略有区别。图 2 重绘版用高斯核密度着色，并以全部面板的最大密度做相对归一化。散点和指标直接来自归档数据。图 4 重绘版将各提前期缺少预报的测试起始月留空。

正文表 1 的归档数值表将末列标为 RF-EQ-NS，与保存的训练/测试 RMSE 对应。最终 Word 和原样导出的 CSV 保留提交稿表头。附表 S1 的重生成版将坐标补齐为带半球标记的完整写法。

## 查看和复核

在项目根目录运行以下命令可复核全部图表。生成步骤直接读取已归档的结果与数据，无需重训、下载原始资料或改写冻结结果。

~~~powershell
# 从最终 Word 提取原始图表
python scripts/export_final_submission.py

# 用归档数据重画五幅图
python scripts/generate_submission_figures.py

# 用归档结果写出七张表
python scripts/generate_submission_tables.py
~~~

generate_submission_figures.py 可用 --figure 1 3 S1 只画指定图。两个生成脚本均接受 --out 指定输出目录。使用单独的输出目录可以与已保存的提交图件并排比较。环境细节见 [requirements.txt](requirements.txt)。仅运行上述三个入口需要 NumPy、Matplotlib、netCDF4、pyshp 和 python-docx，例如可用 python -m pip install numpy matplotlib netCDF4 pyshp python-docx 安装。

原实验入口包括 scripts/02_prepare_data.py（指数和 EOF）、scripts/03_train_models.py（训练与选参）、scripts/06_evaluate.py（评价及 Bootstrap）、scripts/07_diagnostics.py（诊断）和 scripts/08_spatial_patterns.py（OLS 与空间场）。原技术报告的图册使用其自身编号。scripts/01_check_data.py 和部分重跑步骤会访问原始采集路径，完整源文件未重复打包。需要重跑时，可在项目副本中按冻结版本运行。FILE_MANIFEST_SHA256.json 列出本交付包的文件校验值。
