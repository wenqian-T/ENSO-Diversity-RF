"""Chinese empirical report; text and tables derive from locked, saved experimental outputs."""
from common import *
from docx import Document
from docx.shared import Cm,Pt,RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from PIL import Image

M=pd.read_csv(ROOT/'results/metrics/index_metrics.csv');CI=pd.read_csv(ROOT/'results/metrics/bootstrap_intervals.csv')
def row(model,L,split='test',target='EMI'):
 return M[(M.model==model)&(M.lead==L)&(M.split==split)&(M.target==target)].iloc[0]
def val(model,L,metric='RMSE',split='test',target='EMI'):
 return float(row(model,L,split,target)[metric])
def ci(contrast,L,metric='RMSE'):
 return CI[(CI['index']=='EMI')&(CI.lead==L)&(CI.block==12)&(CI.contrast==contrast)&(CI.metric==metric)].iloc[0]
def cif(a):return f'{a.gain:+.3f} [{a.low:+.3f}, {a.high:+.3f}]'
def table(caption,headers,rows,widths=None):return ('table',dict(caption=caption,headers=headers,rows=rows,widths=widths))
def fig(num,caption):return ('fig',dict(number=num,caption=caption))
manifest=json.loads((ROOT/'results/figures/figure_manifest.json').read_text())
files={d['number']:d['file'] for d in manifest}
captions={
1:'图1 研究区域与时间顺序流程。（a）赤道输入 EQ、北半球 N、南半球 S 和标准 EMI 的 A、B、C 区；经度连续跨越日期变更线。（b）异常、训练期降维、独立提前期回归和配对评价流程。两半球始终同时加入核心扩展模型。',
2:'图2 南北半球 SST 的 EOF 诊断。空间型为 EOF1 乘训练 PC1 标准差，单位为 ℃，符号整体可反转；（c、d）训练标准差单位的 PC1，虚线和点线分别标示 2011、2015 年边界；（e、f）累计解释方差，80% 阈值对应北半球10、南半球9模态。所有空间基底、PC 均值和标准差仅由1980—2010年拟合。',
3:'图3 标准 EMI 测试技巧，比较六种基础方法。上排为时间 ACC，下排为 RMSE；左右对应3、6个月。常数气候态的 ACC 不可定义，标为 NA，不按零相关解释。各提前期内所有模型共用目标月份。',
4:'图4 联合副热带信息的 RF 预测增益。ΔACC=EQ-NS−EQ；ΔRMSE=RMSE_EQ−RMSE_EQ-NS，正值表示改善。线段为配对移动时间块 Bootstrap 2000次的点态95%百分位区间，圆点为主块长12个月，方块为6、24个月敏感性。区间条件于已拟合模型。',
5:'图5 目标月份上的观测及 EMI 直接预报。灰色时段为2015/16 El Niño、2020—2023 La Niña及2023/24 El Niño的描述性比较窗口，并非依据 EMI 判定的 Modoki 事件类别。曲线和散点均由真实测试序列生成，未作平滑。',
6:'图6 预测—观测散点、拟合斜率、标准差比和 Bias。虚线为1∶1线，实线为“预测对观测”的最小二乘拟合；各提前期分别评价，不合并样本。StdRatio≈1不保证无偏或低 RMSE，6个月 RF 的振幅压缩尤为明显。',
7:'图7 扩展训练期学习曲线。依次截止1994、1999、2004、2010年，统一在2011—2014年评价，早期预测已换回共同异常参照。EOF、超参数随训练窗口重新拟合，因此曲线同时包含样本规模、样本气候背景和所选模型的变化，不能当作仅操纵样本量的因果实验。',
8:'图8 RF 超参数的训练内部验证剖面。每个参数取值绘出已搜索组合中 RMSE 最小者及其对应 ACC；其余参数并未固定，故为随机搜索的条件最优剖面，不是单因素控制试验。树数面板限于入围结构。线型区分提前期，颜色区分输入组。',
9:'图9 RF-EQ-NS 的分组置换重要性。每次联合置换某变量全部 PC 和三个历史滞后，按12个月连续块重排（尾段从完整块抽取对应位置），重复50次；柱高为测试 RMSE 相对未置换的平均增加，误差棒为50次置换的标准差，不是预测增益的置信区间。相关特征下不表示独立或因果物理贡献。',
10:'图10 训练期 Kendall 超前相关及 HSIC-SPCA1 空间载荷。（a、b）赤道 SST 与未来 EMI 的 tau-b；（c—f）北、南半球当前月原始格点在第一监督方向上的系数，作用于训练标准化、面积加权且变量块归一化的输入，单位为无量纲。完整五变量地图见补图 S2、S3。199次循环移位与所有输入格点联合 BY-FDR 后均无格点通过 q=0.05，故这里绘制未阈值化的描述性空间型。',
11:'图11 2015年11月的 SST 异常及指数驱动空间重建。两列使用同一目标月而提前期不同；观测重复用于直接比较。除观测外，各面板均由训练期固定的 Niño3、Niño4、EMI 空间回归系数乘以相应提前期预测指数重建；持续性也为指数持续性重建。本图不是 RF 直接预报完整 SST 场。共用色标，色标箭头表示超出显示范围。',
12:'图12 指数驱动空间预测技巧。前六幅为各格点在共同测试月份上的时间 ACC；底部为面积加权场 RMSE 和逐月面积加权空间相关的平均 PCC。相同变量共用色标；图中未做格点技巧差异的显著性判定。完整结果另含实测指数重建诊断、直接空间持续性和旧版 RF-Field。'
}

def build_pages():
 pages=[]
 pages.append([
 ('title','赤道海气与南北半球副热带海温信息的 ENSO 预测研究'),
 ('subtitle','标准 EMI 直接预报、随机森林诊断与 HSIC-SPCA 扩展'),
 ('meta','大气与海洋 AI 课程大作业　姓名：________　学号：________'),
 ('h1','摘要'),
 ('p','利用1980—2024年 ERSSTv5 与 GODAS 月资料，本文以标准 El Niño Modoki 指数（EMI）为核心目标，比较随机森林（RF）、Ridge、气候态与持续性预报，检验南北半球副热带 SST 联合信息及监督降维的预测价值。所有气候态、EOF、标准化、HSIC-SPCA 与选参均限制在对应训练期内。最终以1980—2010年训练、2011—2014年验证，2015—2024年作回顾评价。赤道 RF 在3、6个月的测试 RMSE 为0.348、0.418 ℃，低于对应 Ridge 的0.374、0.452 ℃，但配对区间均包含零。加入副热带信息后，ACC 从0.625、0.340升至0.697、0.453，3个月 RMSE 却增至0.372 ℃，6个月仅降至0.405 ℃。HSIC-SPCA 在6个月双半球输入下取得0.387 ℃，改善仍不稳健。诊断显示，月序列高度相关、输入由41增至98维、训练—验证差距及长提前期振幅压缩共同限制泛化；没有证据支持“RF普遍不如Ridge”的预设。指数改善亦未保证 SST 场误差降低。'),
 ('p','关键词：ENSO 多样性；EMI；随机森林；监督主成分；时间外验证'),
 ('h1','1 研究背景与科学问题'),
 ('p','ENSO 事件在异常中心和东西向结构上具有差异，EMI 以中太平洋与两侧异常的对比刻画 Modoki 特征[1]。赤道 SST、纬向风应力和温跃层深度提供状态与海气耦合信息；副热带 SST 可能补充较慢变化的前兆，但也可能主要重复已有信号。因此，新增资料的物理相关性与时间外预测增益必须分开检验。'),
 ('p','Pal 等[2]结合 Kendall 相关、监督特征分析和 RF/SVR 预测 EMI，发现相位可预报而强事件振幅易被低估，SVR 的表现优于 RF。本文借鉴其“相关诊断—监督表示—非线性回归”的思路，同时采用折内变换及严格时间顺序检验。研究依次回答：RF 是否优于三种基线；两半球联合信息是否改善泛化；HSIC-SPCA 是否有效；振幅与空间结构误差如何形成。')
 ])
 folds=pd.read_csv(ROOT/'results/metrics/fold_metrics.csv')
 foldrows=[]
 for end,start,stop in [(1994,1995,1999),(1999,2000,2004),(2004,2005,2010),(2010,2011,2014)]:
  def nn(L,spl):return int(folds[(folds.kind=='RF')&(folds.group=='EQ')&(folds.target=='EMI')&(folds.lead==L)&(folds.train_end==end)&(folds.split==spl)].iloc[0].N)
  foldrows.append([f'1980—{end}',f'{start}—{stop}',f'{nn(3,"train")} / {nn(6,"train")} / {nn(9,"train")}',f'{nn(3,"validation")} / {nn(6,"validation")} / {nn(9,"validation")}'])
 pages.append([
 ('h1','2 数据、指数与训练期特征'),
 ('p','SST 采用 ERSSTv5[3]，Taux 与 D20 复用经检查的 GODAS[4] 原生网格月资料，共540个月，坐标连续且无 Inf。D20 为5—584 m位温剖面首次由暖到冷穿过20 ℃的层间线性插值；无交点不外推。保留长期趋势，不作未来信息平滑。最终模型减去1981—2010年逐月气候态；早期外层及内层验证均改用该折训练气候态。31个验证/测试 D20 输入格点月份缺测只以训练均值填补。'),
 ('eq','EMI(t) = T′A(t) − 0.5 T′B(t) − 0.5 T′C(t)                         (1)'),
 ('p','式（1）区域平均用 cosφ 加权：A 为10°S—10°N、165°E—140°W；B 为15°S—5°N、110°—70°W；C 为10°S—20°N、125°—145°E[1]。从完整全球原始 ERSST 重新计算，覆盖 B 区至70°W；未用旧版止于80°W的局部场替代。Niño3、Niño4、Niño3.4分别为5°S—5°N、150°—90°W；5°S—5°N、160°E—150°W；5°S—5°N、170°—120°W的面积平均，分别训练单输出模型。'),
 ('p','赤道三变量取5°S—5°N、120°E—80°W；北半球取10°—40°N、120°E—80°W，南半球取10°—40°S、120°E—70°W（图1）。各变量独立 EOF，异常矩阵乘 √cosφ，使平方范数对应 cosφ 面积度量。基底、海洋掩膜、缺测均值仅由训练期资料确定，验证及测试只投影。最终80%阈值分别保留 SST/Taux/D20 的2/8/3模态、北/南的10/9模态，北、南 EOF1 解释30.6%、32.0%（图2）。PC以训练均值、标准差标准化。'),
 ('p','EQ 使用赤道三变量；EQ-NS 同时加入两个半球 PC，不设置单半球模型。每个 PC 展开为 t、t−1、t−2，再加月份正余弦，维度分别为3×13+2=41与3×32+2=98。3、6、9个月各自直接拟合 y(t+L)=fL[X(t)]，不把上一步预测递推成下一月输入。'),
 table('表1 外层时间划分及有效样本数；每格依次为3/6/9个月。',['训练期','验证期','训练样本','验证样本'],foldrows,[4,4,4.5,4.5]),
 ('p','起报和目标月份须同属该阶段；训练首端损失2个月历史，末端损失 L 个月目标，故最终 Ntrain=372−2−L=367/364；验证可用此前已观测历史，Nval=48−L=45/42；测试 Ntest=120−L=117/114。测试有效目标分别为2015年4月、7月至2024年12月。训练目标早于下一阶段起报，不存在标签重叠。')
 ])
 params=[]
 for group in ['EQ','EQ-NS']:
  for L in [3,6,9]:
   rf=json.loads((ROOT/f'results/models/RF_{group}_EMI_L{L}_F2010.json').read_text());rg=json.loads((ROOT/f'results/models/Ridge_{group}_EMI_L{L}_F2010.json').read_text());p=rf['params']
   params.append([group,str(L),f'{rf["trees"]}/{p["max_depth"] or "不限"}/{p["min_samples_leaf"]}/{p["min_samples_split"]}/{p["max_features"]}',str(rg['params']['alpha']),f'{rf["training_CV_RMSE"]:.3f}'])
 pages.append([
 ('h1','3 模型、嵌套时间验证与评价'),
 ('p','气候态预测异常为0，持续性为起报月指数。Ridge 对相同 PC 输入施加 L2 正则[6]，α候选为0.01、0.1、1、10、100、1000。RF 使用 RandomForestRegressor、bootstrap=True，以重采样回归树的叶内目标平均形成集成[5]。每个目标独立训练，不再使用旧版多输出 SST-PC 模型作为主实验。'),
 ('p','表1每个外层训练期内部，再设更早的扩展训练—验证窗选参；最终内部窗依次为训练截止1994/1999/2004年、验证1995—1999/2000—2004/2005—2010年。折内重新拟合气候态、EOF、PC标准化及监督投影。外层验证仅用于独立诊断，不反向修改该折模型；2015—2024年不进入数值选参。全部模型参数与哈希锁定后才统一输出该阶段评价。'),
 ('p','RF 的深度候选为3、5、8、12、不限；叶样本数3、5、10、20、40；分裂样本数2、5、10；特征比例为sqrt、0.5、1.0。核心 EMI 固定抽取36组结构，辅助指数18组；先以100树筛选，前三组再比较100/300/500树，按平均内部验证 RMSE 选择，500树在最优值1%以内时优先。五个种子7、21、42、84、123检验最终 EMI RF 稳定性，主结果种子42（表2）。'),
 table('表2 最终 EMI 参数。RF 依次为树数/深度/最小叶样本/最小分裂样本/max_features；末列为 RF 内部验证 RMSE（℃）。',['输入','月','RF 参数','Ridge α','RF-CV'],params,[2,1,9,2.2,2.8]),
 ('p','监督扩展用相同物理区域、三个月原始格点异常，而非仅对41/98个 EOF 特征再降维。各格点按训练标准差归一，乘面积权重，各变量块再按面积总量归一，保留月份编码。设 X∈Rp×n，H=I−11ᵀ/n，取 Q=XHKyHXᵀ 的正特征方向[7]。线性目标核 Ky=yyᵀ 仅有一个有效方向；RBF 目标核的带宽取训练标准化 EMI 非零配对距离中位数。候选维数1/2/3/5/8受有效秩限制，核与维数只按内层误差选定，采用对偶低秩计算。RF 参数复用对应 EOF-RF 的折内选择，以控制回归器差异；RBF 目标核不等于非线性输入嵌入。'),
 ('p','评价 ACC、RMSE、MAE、Bias、预测/观测标准差比和预测对观测斜率。配对移动块 Bootstrap[8]共2000次，主块长12个月，6/24个月为敏感性；ΔACC=新−参照，ΔRMSE=参照误差−新误差。报告固定模型的点态95%百分位区间，未包含重训练不确定性，亦未对多项技巧比较校正。')
 ])
 methods=['Climatology','Persistence','Ridge-EQ','RF-EQ','Ridge-EQ-NS','RF-EQ-NS']
 scores=[]
 for n in methods:
  scores.append([n]+[(f'{val(n,L,metric):.3f}' if np.isfinite(val(n,L,metric)) else 'NA') for L,metric in [(3,'ACC'),(3,'RMSE'),(6,'ACC'),(6,'RMSE'),(6,'StdRatio')]])
 pages.append([
 ('h1','4 基础技巧与联合副热带信息'),
 table('表3 EMI 测试技巧；RMSE 单位 ℃，标准差比无量纲。',['模型','ACC₃','RMSE₃','ACC₆','RMSE₆','振幅比₆'],scores,[5,2.2,2.5,2.2,2.5,2.6]),
 ('p',f'RF-EQ 相对气候态的 RMSE 增益为 {cif(ci("RF_EQ_vs_Climatology",3))} ℃和 {cif(ci("RF_EQ_vs_Climatology",6))} ℃。3个月 RF 尚不及持续性；6个月 RMSE 降低0.043 ℃，ACC却低0.141，两项区间均含零。与对应 Ridge 相比，RF 在两个提前期的 RMSE 点估计均较小，但优势的12个月块区间亦均跨零；不能据此宣称稳定的非线性优势（图3）。'),
 fig(4,captions[4]),
 ('p',f'两半球联合输入使 RF 的 ACC 提高0.072、0.113，但 RMSE 增益分别为 {cif(ci("RF_NS_gain",3))} ℃、{cif(ci("RF_NS_gain",6))} ℃（图4）。3个月偏差由+0.037增至+0.147 ℃，振幅比由0.703变为0.985，表明相关性改善与偏差恶化并存；6个月振幅比却由0.384降至0.299。Ridge 联合输入两个提前期 RMSE 均恶化，因此新增 SST 不自动产生泛化收益。')
 ])
 pages.append([
 ('h1','5 Kendall 诊断与监督特征工程'),
 ('p','仅用1980—2010年计算五类输入与未来 EMI 的 Kendall tau-b，以199次共享非零循环移位保持时间相关结构，再对每个提前期全部输入格点作 BY-FDR 校正[9]。3个月赤道 SST 最大 τ 为0.511，北、南半球分别为0.488、0.415；6个月较弱。但主 BY 检验无格点通过 q=0.05。最小可分辨 p=0.005且校正保守，故不能据此认定不存在关联。BH 敏感性结果另存，未用于筛选；图10展示描述性未阈值化结构。'),
 fig(10,captions[10]),
 ('p','最终四个 SPCA-RF 均在内部验证选中 RBF 目标核、2个成分。其压缩前原始格点历史矩阵为27,665维（EQ）和34,688维（EQ-NS），并非从98维直接压到2维。3个月 EQ/双半球测试 RMSE 为0.392/0.404 ℃，均劣于对应 EOF-RF；6个月为0.430/0.387 ℃，仅双半球组点估计改善，增益0.019 ℃的区间为[−0.040,+0.077] ℃。监督方向虽减少回归器输入，并未保证泛化。两种表示的格点标准化和变量块度量也不同，不能将差异全部归因于 HSIC。')
 ])
 pages.append([
 ('h1','6 RF 预测局限的机器学习诊断'),
 ('sub','Why Does Random Forest Underperform Ridge Regression in ENSO Prediction?'),
 ('p','本实验首先检验该命题是否成立：EMI 上 RF 的 RMSE 点估计优于 Ridge；但3个月 Niño4 的 RF-EQ RMSE 为0.526 ℃，明显高于 Ridge 的0.367 ℃，两者 ACC 为0.849、0.910；3个月 Niño3.4 亦为0.550对0.515 ℃。Niño4 的 RF训练 RMSE 为0.162 ℃，低于 Ridge 的0.246 ℃；测试绝对偏差却更大（0.360对0.221 ℃），振幅比更小（0.721对0.879），支持时间外泛化差距和振幅压缩的诊断，尚非因果证明。RF在不同任务中排序不同，以下据实际结果分析。'),
 ('p','（1）样本独立性和维度。EMI 训练月序列一阶相关0.938。按初始正自相关积分估计，367个月对应均值估计的有效样本约19；AR(1)近似约12，两者均非 RF 的精确独立训练样本数。双半球输入维数增139%，特征/样本比由0.112增至0.267。北、南 PC 与赤道 PC 最大绝对相关为0.604、0.767，说明存在冗余，但相关矩阵不足以证明无条件独立预测信息。'),
 fig(7,captions[7]),
 ('p','（2）拟合与泛化。3个月 RF-EQ 的训练/验证/测试 RMSE 为0.143/0.284/0.348 ℃，双半球为0.113/0.361/0.372 ℃，增加特征增强了样本内拟合却未降低外部误差。6个月双半球采用浅树，训练/验证/测试为0.352/0.358/0.405 ℃，不存在同样大的训练—验证落差，却有强振幅压缩。学习曲线不随样本增加单调下降（图7）；其中气候阶段、EOF和参数同时改变，尚不能单独识别“增加样本”的因果效应。')
 ])
 pages.append([
 ('h1','6 RF 诊断：复杂度、振幅与解释性'),
 ('p','（3）参数和随机性。最终3个月 EQ/双半球深度为8/12且使用全部特征，6个月分别为不限深度/深度3且 max_features=sqrt。双半球6个月选择100树，500树不满足内部误差1%容差，未人为统一成500树（表2、图8）。五种子测试 RMSE 范围依次为 EQ3：0.345—0.349、EQ6：0.418—0.424、NS3：0.370—0.376、NS6：0.393—0.410 ℃；NS6对随机性更敏感。超参数剖面受到其他参数共同变化影响，不能解释为单因素因果。'),
 ('p','（4）振幅与外推。6个月 RF-EQ/双半球标准差比为0.384/0.299，斜率0.131/0.135，支持过度平滑（图5、6）。训练 EMI 范围为[−1.587,1.004] ℃，测试为[−0.930,0.849] ℃，没有超出训练目标极值的月份，因此不能把“硬外推边界”认定为该任务主因；叶节点平均收缩是可能机制。以训练 EMI 的±1σ作描述性极端阈值，6个月正极端只有7个月，RF-EQ/双半球偏差为−0.643/−0.544 ℃，负极端20个月偏差为+0.554/+0.632 ℃，提示暖冷两端均被拉向均值。'),
 fig(9,captions[9]),
 ('p','（5）信息利用。3个月双半球 RF 的赤道 SST 组置换影响最大；6个月 D20 最大，而副热带两组影响较小（图9）。置换破坏相关结构，不能等同独立物理贡献或替代重新训练的联合消融。季节诊断中 RF-EQ 的3个月目标春季/秋季 RMSE 为0.289/0.438 ℃，但每季仅约27—30个相关月份，未确证春季可预报障碍。固定3个月历史、80% EOF截断可能漏掉记忆或弱方差信号，本轮未改变历史长度或阈值验证其因果作用。RF 的非线性增益仍需更长独立资料和重复时间外检验。')
 ])
 field=pd.read_csv(ROOT/'results/spatial_patterns/field_metrics.csv');fr=[]
 for name in ['Observed-index diagnostic','Persistence-Pattern','Ridge-EQ-Pattern','RF-EQ-Pattern','Ridge-EQ-NS-Pattern','RF-EQ-NS-Pattern']:
  a=field[(field.model==name)&(field.lead==3)].iloc[0];b=field[(field.model==name)&(field.lead==6)].iloc[0]
  fr.append([name.replace('-Pattern',''),f'{a.RMSE:.3f}',f'{b.RMSE:.3f}',f'{a.PCC:.3f}',f'{b.PCC:.3f}'])
 pages.append([
 ('h1','7 指数驱动空间重建、结论与局限'),
 ('p','仅用训练期逐格点拟合 SST′=b₀+b₃Niño3+b₄Niño4+bMEMI，再代入三个独立模型的未来预测指数，重建20°S—20°N、120°E—80°W异常场。评价面积加权 RMSE、格点时间 ACC、逐月加权空间 PCC、空间振幅比与暖中心误差（图11、12）。这属于指数驱动回归重建，不能称为 RF 直接预报完整 SST。'),
 table('表4 空间重建的测试 RMSE（℃）及平均 PCC；实测指数项为诊断，不是预报。',['驱动指数方法','RMSE₃','RMSE₆','PCC₃','PCC₆'],fr,[6.2,2.7,2.7,2.7,2.7]),
 ('p','即使代入真实未来指数，重建 RMSE 仍约0.424 ℃，体现三指数表示的限制，不能视为预测误差下界的严格理论值。3个月 RF-EQ 场误差0.588 ℃高于 Ridge 的0.521 ℃，说明 EMI 改善未抵消辅助指数误差与空间表示损失。6个月联合 RF 暖中心绝对误差为33.3°，较 EQ 的41.2°小；暖月仅按 Niño3.4>0.5 ℃定义，并非事件分类。旧 RF-Field 结果仅作附加参照，其目标、区域及超参数不同，不能归因为本轮方法差异。'),
 ('p','主要结论为：（1）RF 在 EMI 上具有一定技巧，3个月仍未超过持续性，相对 Ridge 的优势尚不稳健；（2）副热带联合输入提高 ACC，却不一致地降低 RMSE 或改善振幅；（3）HSIC-SPCA 的6个月双半球点估计较好，但没有稳健增益证据；（4）样本相关性、冗余、拟合差距与长提前期收缩是实际限制，RF优劣取决于目标与指标；（5）指数预测和 SST 空间结构必须分别评价。'),
 ('p','研究局限：2015—2024年已在旧项目中查看，本次属于修订后的回顾评价，非研究者盲测；归档资料未复原实时发布版本及延迟。保留趋势使循环移位/分块方法的近似平稳假设受限；有限事件、参数抽样与固定模型区间不覆盖全部不确定性。下一步应预注册未来时期或独立滚动窗，检验更长历史、EOF阈值、监督表示和振幅校准，并将表示误差与回归误差分开。'),
 ('p','AI使用说明：AI协助项目检查、Python编程、文献检索、真实数据运算、绘图和报告起草。表图均来自保存的实际运行结果，未生成模拟观测或虚构文献。提交者应核对数据许可、引用、姓名学号及课程规范，并对解释与最终内容负责。正文为8页；参考文献和完整图件附录另计。')
 ])
 return pages


# Revision: add lead9, retaining the original verified3/6month models unchanged.
captions[3]='图3 标准 EMI 测试技巧。三行依次为提前3、6、9个月，左列ACC、右列RMSE；常数气候态ACC标为NA。各提前期内模型使用相同月份，跨提前期样本数为117、114、111，另保存共同111个目标月份的敏感性评价。负ACC完整显示，未截去不利结果。'
captions[6]='图6 预测—观测散点与振幅诊断。列依次为3、6、9个月，行为Ridge-EQ、RF-EQ、RF-EQ-NS。虚线为1∶1线，实线为预测对观测拟合；标示斜率、预测/观测标准差比和Bias。9个月相关性明显降低，即使振幅比比6个月回升，也未恢复有效相位预测。'
captions[10]='图10 训练期 Kendall 超前相关及 HSIC-SPCA1 载荷。三列依次为3、6、9个月；（a—c）赤道SST的tau-b，（d—i）北、南半球当前月的第一监督方向载荷，作用于标准化、面积及变量块归一化输入。完整五变量见补图S2、S3。199次循环移位和每个提前期全输入格点BY-FDR后均无格点通过q=0.05，因此绘制未阈值化的描述性空间型，不代表显著区域筛选。'
captions[11]=captions[11].replace('两列使用同一目标月而提前期不同','三列使用同一目标月，提前期依次为3、6、9个月')
captions[12]=captions[12].replace('前六幅','前九幅').replace('旧版 RF-Field','按版本分列的旧版 RF-Field')
base_build_pages=build_pages
def build_pages():
 pages=base_build_pages()
 pages[0][1]=('subtitle','标准 EMI 提前3、6、9个月的直接预报与监督特征工程')
 pages[0][4]=('p','利用1980—2024年 ERSSTv5 与 GODAS 月资料，本文比较随机森林（RF）、Ridge、气候态与持续性预报，检验南北半球副热带 SST 联合信息及监督特征工程。各变换和选参仅使用对应训练期，最终以1980—2010年训练、2011—2014年验证，2015—2024年回顾评价。赤道RF提前3、6、9个月的测试RMSE为0.348、0.418、0.486 ℃，均低于对应Ridge的0.374、0.452、0.551 ℃；但9个月仍劣于零异常气候态的0.449 ℃，其ACC仅0.081。联合副热带信息后，RF的ACC为0.697、0.453、0.152，RMSE为0.372、0.405、0.457 ℃，联合误差增益区间均跨零。HSIC-SPCA的9个月赤道组ACC升至0.390，相位改善具有点态统计证据，但RMSE改善仍未确证。诊断表明，小样本相关性、冗余、时间外泛化差距、振幅失配和去相关共同限制表现；指数误差改善也未保证SST空间结构合理。')
 # Update sample accounting while keeping unchanged data/EOF descriptions.
 for k,(kind,item) in enumerate(pages[1]):
  if kind=='p' and item.startswith('起报和目标月份'):
   pages[1][k]=('p','起报和目标月份须同属该阶段。训练首端损失2个月历史、末端损失L个月目标，Ntrain=372−2−L=367/364/361；验证与测试可用此前观测历史，Nval=48−L=45/42/39，Ntest=120−L=117/114/111，依次对应3/6/9个月。有效测试目标始于2015年4月、7月、10月，均止于2024年12月；另按共同111个目标月份（2015年10月起）比较提前期。训练目标早于下一阶段起报，无标签重叠。')
 pages[2].insert(2,('p','3/6个月模型、EOF及预测原样继承且通过哈希核对；仅新增9个月，沿用训练内选参，不按测试结果修改旧模型。'))
 for k,(kind,item) in enumerate(pages[2]):
  if kind!='p':continue
  if item.startswith('表1每个外层'):
   pages[2][k]=('p','每个外层训练期再用更早的扩展窗选参；最终内部窗训练至1994/1999/2004年，分别验证1995—1999/2000—2004/2005—2010年。气候态、EOF、标准化及监督投影随折重拟合；外层验证不反向调参，测试不参与选择。参数及配置先锁定，再统一评价。')
  elif item.startswith('监督扩展用相同'):
   pages[2][k]=('p','HSIC-SPCA[7]使用原始格点历史，训练期格点标准化、面积及变量块归一化后保留月份编码。设X∈Rp×n、H=I−11ᵀ/n，取Q=XHKyHXᵀ的正特征方向。线性Ky=yyᵀ秩至多1；RBF带宽为训练标准化EMI非零配对距离中位数。候选1/2/3/5/8维受秩约束，按内层误差选择，采用对偶计算；RF沿用对应EOF模型参数。RBF为目标核，输入投影仍为线性。')
  elif item.startswith('评价 ACC'):
   pages[2][k]=('p','评价ACC、RMSE、MAE、Bias、标准差比及斜率。配对移动块Bootstrap[8]2000次，主块长12月、敏感性6/24月。ΔACC=新−参照，ΔRMSE=参照误差−新误差；95%点态百分位区间条件于固定模型，未覆盖重训练及多重检验。')
 names=['Climatology','Persistence','Ridge-EQ','RF-EQ','Ridge-EQ-NS','RF-EQ-NS']
 scores=[[n]+[(f'{val(n,L,m):.3f}' if np.isfinite(val(n,L,m)) else 'NA') for L in [3,6,9] for m in ['ACC','RMSE']] for n in names]
 pages[3]=[
 ('h1','4 基础技巧与副热带联合信息'),
 table('表3 EMI测试技巧；下标为提前月数，RMSE单位℃。',['模型','ACC₃','RMSE₃','ACC₆','RMSE₆','ACC₉','RMSE₉'],scores,[4.7,2.05,2.05,2.05,2.05,2.05,2.05]),
 ('p','3个月持续性优于RF；6个月RF误差低于持续性，但相关性较低。9个月RF-EQ虽比Ridge少0.065 ℃，主12月块区间为[+0.004,+0.114] ℃，24月块却包含零；RF-EQ-NS相对Ridge的0.060 ℃优势在三种块长下均同号，但未校正多重比较。两组RF的9个月RMSE仍高于气候态，不能由相对排序宣称具有有效绝对技巧（图3）。'),
 fig(4,captions[4]),
 ('p','联合副热带输入的RF误差增益在3/6/9个月为−0.023/+0.013/+0.029 ℃；对应12月块区间分别为[−0.066,+0.046]、[−0.044,+0.065]、[−0.067,+0.110] ℃，均含零（图4）。9个月ACC提高0.071，亦不显著。Ridge联合输入在3/6个月误差增大，9个月降低0.034 ℃但ACC仍为负。共同111个目标月份上，RF-EQ的RMSE为0.355/0.423/0.486 ℃，随提前期变差的结论保持。')]
 pages[4]=[
 ('h1','5 Kendall诊断与监督特征工程'),
 ('p','仅用训练期资料计算五类变量与未来EMI的Kendall tau-b，199次共享循环移位保留时间依赖，每个提前期内对全输入格点作BY-FDR[9]。赤道SST最大τ随3/6/9个月降低，9个月为0.226，北半球为0.323。主检验均无格点通过q=0.05；最小p=0.005及保守校正限制检验功效，不能据此认定无关联。图10及补图为描述性结构，未作为筛选掩膜。'),
 fig(10,captions[10]),
 ('p','最终六组SPCA-RF均选择RBF目标核，3/6个月保留2个成分、9个月保留5个；压缩前EQ/双半球原始历史矩阵为27,665/34,688维。9个月EQ的ACC从0.081升至0.390，增益0.309的12月块区间为[0.035,0.582]，6/24月块亦同号；这是未校正的点态相位增益。RMSE从0.486降至0.436 ℃，增益区间[−0.027,+0.111] ℃仍跨零。双半球9个月为0.439 ℃，略逊仅赤道；3个月两组SPCA均较差。监督降维改善并不普适，且标准化与块度量也改变，不能将全部差异归因于HSIC。')]
 pages[5]=[
 ('h1','6 RF预测局限的机器学习诊断'),
 ('sub','Why Does Random Forest Underperform Ridge Regression in ENSO Prediction?'),
 ('p','该命题依赖目标。EMI上RF的RMSE点估计优于Ridge，但3个月Niño4测试RMSE为0.526对0.367 ℃，训练却为0.162对0.246 ℃，表明更强样本内拟合未转化为泛化优势。相应测试绝对偏差为0.360对0.221 ℃、振幅比0.721对0.879，支持偏差与收缩诊断，而非动力学因果证明。'),
 ('p','（1）样本和维度。EMI训练月序列一阶相关0.938；367个月对应均值估计的有效样本约19，AR(1)近似约12，不能视作RF精确独立样本数。EQ至双半球维度由41增至98，北/南PC与赤道PC最大绝对相关0.604/0.767，存在冗余。9个月仅361个配对训练样本，特征/样本比约0.114/0.271。'),
 fig(7,captions[7]),
 ('p','（2）泛化差距。3个月RF-EQ训练/验证/测试RMSE为0.143/0.284/0.348 ℃；9个月变为0.214/0.414/0.486 ℃，ACC由训练0.947降至验证0.132、测试0.081。双半球9个月误差为0.306/0.383/0.457 ℃。不能将9个月失败仅归于目标振幅偏小；时间外关系不稳定和去相关更为突出。学习曲线并不随样本增加单调下降；其中EOF、参数与气候背景同时变化，不能单独识别样本量的因果效应。')]
 pages[6]=[
 ('h1','6 RF诊断：复杂度、振幅与解释性'),
 ('p','（3）超参数与随机性。9个月EQ选100树、深度12、max_features=0.5；双半球选500树、深度5、sqrt。其余参数和3/6个月结果见表2及图8。五种子测试RMSE范围在9个月为EQ 0.482—0.505、双半球0.449—0.457 ℃，均未低于同月气候态0.4492 ℃，较差的绝对技巧并非主种子偶然造成。超参数曲线是已搜索组合的条件最优剖面，不是单因素控制试验。'),
 ('p','（4）振幅与去相关。RF-EQ的3/6/9个月标准差比为0.703/0.384/0.463，双半球为0.985/0.299/0.397，并非随提前期单调压缩（图5、6）。9个月EQ的MSE中偏差、振幅失配、去相关分别约占3.7%、24.3%、71.9%。训练EMI范围[−1.587,1.004] ℃，测试未超出，不能认定硬外推边界是主因；叶内平均收缩仅为可能机制。'),
 fig(9,captions[9]),
 ('p','（5）模型依赖与信息冗余。3个月赤道SST、6个月D20的分组置换影响较大；9个月双半球的D20置换仅使RMSE增加0.007 ℃，南半球置换反而平均减少0.008 ℃（置换标准差0.011 ℃）。这提示依赖不稳定，不能解释成独立物理因果贡献。相关输入的替代性也会影响重要性。季节结果另存，但每季仅约27—30个相关月份；固定3个月历史和80% EOF截断是否漏掉长期记忆或弱方差信号，本轮未另行控制验证。')]
 field=pd.read_csv(ROOT/'results/spatial_patterns/field_metrics.csv');fr=[]
 for n in ['Observed-index diagnostic','Persistence-Pattern','Ridge-EQ-Pattern','RF-EQ-Pattern','Ridge-EQ-NS-Pattern','RF-EQ-NS-Pattern']:
  label='实测指数（诊断）' if n.startswith('Observed') else n.replace('-Pattern','')
  fr.append([label]+[f'{float(field[(field.model==n)&(field.lead==L)].iloc[0][m]):.3f}' for L in [3,6,9] for m in ['RMSE','PCC']])
 pages[7]=[
 ('h1','7 空间结构、主要结论与局限'),
 ('p','以训练期OLS拟合SST′=b₀+b₃Niño3+b₄Niño4+bMEMI，再代入独立预测的三个指数，重建20°S—20°N、120°E—80°W异常场。评价面积加权RMSE、格点ACC、空间PCC、振幅及暖中心偏差（图11、12）。这不是RF直接预报完整SST场。'),
 table('表4 空间重建RMSE（℃）及平均PCC；实测未来指数项仅为诊断。',['驱动方法','RMSE₃','PCC₃','RMSE₆','PCC₆','RMSE₉','PCC₉'],fr,[4.7,2.05,2.05,2.05,2.05,2.05,2.05]),
 ('p','真实指数重建仍有约0.42 ℃误差，反映三指数表示限制，并非严格理论下界。9个月RF-EQ及双半球场RMSE为0.716/0.684 ℃，均高于对应Ridge的0.700/0.674 ℃；PCC仅0.031/0.049。EMI误差改善未保证空间合理。双半球暖中心平均绝对误差从EQ的55.2°降至35.9°，但暖月仅按Niño3.4>0.5 ℃定义。上一版RF-Field仅3/6个月；更早v1归档有9个月结果（0.703/0.693 ℃），已单列辅助，未与上一版同名混用。'),
 ('p','主要结论：（1）RF相对Ridge的误差较小，但9个月核心RF仍不及气候态，绝对技巧需单独评价；（2）联合副热带信息提高三提前期ACC，但误差增益均不稳健；（3）9个月监督特征工程改善赤道组相位相关，误差优势未确证；（4）相关小样本、冗余、泛化差距、振幅失配与去相关共同限制RF；（5）指数技巧和空间场技巧须分别检验。'),
 ('p','局限与展望：2015—2024年已在旧研究查看，本轮是增加提前期的修订回顾评价，非研究者盲测；归档资料未复原实时版本和延迟。保留趋势影响分块与循环移位的近似平稳假设；点态区间未覆盖重训练和多重方法比较。应以未来资料或预注册滚动窗，继续检验历史长度、表示、降维阈值及振幅校准。'),
 ('p','AI使用说明：AI协助检查、编程、真实资料运算、检索、绘图及起草；无模拟观测或虚构文献。3/6个月继承模型及预测已核对不变。提交者需填写姓名学号、核对课程规范并承担最终内容责任。正文8页，参考文献和图件附录另计。')]
 return pages


REFS=[
'[1] Ashok K, Behera S K, Rao S A, et al. El Niño Modoki and its possible teleconnection[J]. Journal of Geophysical Research: Oceans, 2007, 112: C11007. DOI: 10.1029/2006JC003798.',
'[2] Pal M, Maity R, Ratnam J V, et al. Long-lead Prediction of ENSO Modoki Index using Machine Learning algorithms[J]. Scientific Reports, 2020, 10: 365. DOI: 10.1038/s41598-019-57183-3.',
'[3] Huang B, Thorne P W, Banzon V F, et al. Extended Reconstructed Sea Surface Temperature, Version 5 (ERSSTv5): Upgrades, Validations, and Intercomparisons[J]. Journal of Climate, 2017, 30: 8179–8205. DOI: 10.1175/JCLI-D-16-0836.1.',
'[4] Behringer D W, Xue Y. Evaluation of the global ocean data assimilation system at NCEP: The Pacific Ocean[C]. 84th AMS Annual Meeting, 2004, Paper 2.3. https://ams.confex.com/ams/84Annual/techprogram/paper_70720.htm.',
'[5] Breiman L. Random Forests[J]. Machine Learning, 2001, 45: 5–32. DOI: 10.1023/A:1010933404324.',
'[6] Hoerl A E, Kennard R W. Ridge Regression: Biased Estimation for Nonorthogonal Problems[J]. Technometrics, 1970, 12: 55–67. DOI: 10.1080/00401706.1970.10488634.',
'[7] Barshan E, Ghodsi A, Azimifar Z, et al. Supervised principal component analysis: Visualization, classification and regression on subspaces and submanifolds[J]. Pattern Recognition, 2011, 44: 1357–1371. DOI: 10.1016/j.patcog.2010.12.015.',
'[8] Künsch H R. The Jackknife and the Bootstrap for General Stationary Observations[J]. The Annals of Statistics, 1989, 17: 1217–1241. DOI: 10.1214/aos/1176347265.',
'[9] Benjamini Y, Yekutieli D. The control of the false discovery rate in multiple testing under dependency[J]. The Annals of Statistics, 2001, 29: 1165–1188. DOI: 10.1214/aos/1013699998.'
]

def main():
 assert (ROOT/'results/spatial_patterns/spatial_QA.json').exists()
 pages=build_pages();doc=Document();sec=doc.sections[0];sec.page_width=Cm(21);sec.page_height=Cm(29.7);sec.top_margin=Cm(1.8);sec.bottom_margin=Cm(1.8);sec.left_margin=sec.right_margin=Cm(2);sec.header_distance=Cm(.7);sec.footer_distance=Cm(.7)
 for sn in ['Normal','Title','Heading 1','Heading 2','Caption']:
  s=doc.styles[sn];s.font.name='Times New Roman';s._element.rPr.rFonts.set(qn('w:eastAsia'),'宋体');s.font.size=Pt(12);s.font.color.rgb=RGBColor(0,0,0);s.paragraph_format.space_after=Pt(3);s.paragraph_format.space_before=Pt(0);s.paragraph_format.line_spacing=1.5
 doc.styles['Heading 1'].font.bold=True;doc.styles['Heading 1'].paragraph_format.space_after=Pt(6);doc.styles['Caption'].font.size=Pt(10);doc.styles['Caption'].paragraph_format.line_spacing=1.0;doc.styles['Caption'].paragraph_format.space_after=Pt(5)
 # The bundled default Title style contains a decorative blue rule: remove it.
 for border in list(doc.styles['Title']._element.xpath('./w:pPr/w:pBdr')):border.getparent().remove(border)
 # Prevent Word compressing the publication-quality figure images.
 settings=doc.settings.element;comp=OxmlElement('w:doNotAutoCompressPictures');settings.append(comp)
 header=sec.header.paragraphs[0];header.text='大气与海洋 AI 课程研究报告　|　标准 EMI 与随机森林';header.alignment=WD_ALIGN_PARAGRAPH.RIGHT
 for run in header.runs:run.font.size=Pt(9)
 footer=sec.footer.paragraphs[0];footer.alignment=WD_ALIGN_PARAGRAPH.CENTER;run=footer.add_run();fld=OxmlElement('w:fldSimple');fld.set(qn('w:instr'),'PAGE');run._r.addnext(fld)
 markdown=['# 赤道海气与南北半球副热带海温信息的 ENSO 预测研究','\n> 正文8页；参考文献与图件附录另计。数值以保存的真实实验结果为准。\n']
 def paragraph(text,style=None):
  p=doc.add_paragraph(text,style);p.paragraph_format.widow_control=True
  if style is None:p.paragraph_format.first_line_indent=Cm(.74)
  return p
 def additem(kind,item):
  if kind in ['h1','sub']:
   p=paragraph(item,'Heading 1' if kind=='h1' else 'Heading 2');p.paragraph_format.keep_with_next=True
   if kind=='sub':p.runs[0].font.size=Pt(10.5);p.paragraph_format.line_spacing=1.0
   markdown.append(('## ' if kind=='h1' else '### ')+item)
  elif kind in ['title','subtitle','meta']:
   p=paragraph(item,'Title' if kind=='title' else None);p.alignment=WD_ALIGN_PARAGRAPH.CENTER;p.paragraph_format.first_line_indent=0;p.paragraph_format.line_spacing=1.2;p.paragraph_format.space_after=Pt(6)
   if kind=='title':
    for border in list(p._p.xpath('./w:pPr/w:pBdr')):border.getparent().remove(border)
   for r in p.runs:r.font.size=Pt({'title':17,'subtitle':12,'meta':10.5}[kind]);r.bold=kind=='title'
   markdown.append(item)
  elif kind=='p':paragraph(item);markdown.append(item)
  elif kind=='eq':
   p=paragraph('');p.paragraph_format.first_line_indent=0;p.alignment=WD_ALIGN_PARAGRAPH.CENTER;m=OxmlElement('m:oMath');mr=OxmlElement('m:r');mt=OxmlElement('m:t');mt.text=item;mr.append(mt);m.append(mr);p._p.append(m);markdown.append(item)
  elif kind=='fig':
   n=item['number'];p=paragraph('');p.paragraph_format.first_line_indent=0;p.paragraph_format.line_spacing=1;p.paragraph_format.space_after=Pt(2);p.add_run().add_picture(str(ROOT/f'results/figures/{files[n]}.png'),width=Cm(17));p.paragraph_format.keep_with_next=True
   paragraph(item['caption'],'Caption');markdown.extend([f'![图{n}](../results/figures/{files[n]}.png)',item['caption']])
  elif kind=='table':
   p=paragraph(item['caption'],'Caption');p.paragraph_format.keep_with_next=True
   t=doc.add_table(rows=1,cols=len(item['headers']));t.autofit=False
   widths=item.get('widths') or [17/len(item['headers'])]*len(item['headers']);scale=17/sum(widths);widths=[w*scale for w in widths]
   for j,h in enumerate(item['headers']):t.rows[0].cells[j].text=h
   for row0 in item['rows']:
    cells=t.add_row().cells
    for j,v in enumerate(row0):cells[j].text=str(v)
   for ri,r0 in enumerate(t.rows):
    trpr=r0._tr.get_or_add_trPr();avoid=OxmlElement('w:cantSplit');trpr.append(avoid)
    if ri==0:rep=OxmlElement('w:tblHeader');trpr.append(rep)
    for j,c in enumerate(r0.cells):
     c.width=Cm(widths[j]);tcpr=c._tc.get_or_add_tcPr();borders=OxmlElement('w:tcBorders')
     for edge in ['top','bottom','left','right']:
      elem=OxmlElement('w:'+edge);elem.set(qn('w:val'),'single' if (edge=='top' and ri==0) or (edge=='bottom' and ri in [0,len(t.rows)-1]) else 'nil');elem.set(qn('w:sz'),'6');borders.append(elem)
     tcpr.append(borders)
     for p0 in c.paragraphs:
      p0.paragraph_format.line_spacing=1.0;p0.paragraph_format.space_after=Pt(3);p0.paragraph_format.space_before=Pt(3)
      for r in p0.runs:r.font.size=Pt(9.5);r.bold=ri==0
   markdown.extend([item['caption'],'| '+' | '.join(item['headers'])+' |','| '+' | '.join(['---']*len(item['headers']))+' |']+['| '+' | '.join(map(str,r))+' |' for r in item['rows']])
 def newpage():
  # Apply page-break-before to the next generated paragraph, avoiding an empty break page.
  p=doc.add_paragraph();p.paragraph_format.page_break_before=True;p.paragraph_format.space_after=0;p.paragraph_format.space_before=0;p.paragraph_format.line_spacing=1;p.paragraph_format.keep_with_next=True
  p.paragraph_format.widow_control=False
  p.add_run().font.size=Pt(1)
 for i,page in enumerate(pages):
  if i:newpage()
  for kind,item in page:additem(kind,item)
 newpage();additem('h1','参考文献')
 for ref in REFS:
  p=paragraph(ref);p.paragraph_format.first_line_indent=0;p.paragraph_format.line_spacing=1.15;p.paragraph_format.space_after=Pt(7)
  for r in p.runs:r.font.size=Pt(10.5)
  markdown.append(ref)
 p=paragraph('数据和制图来源：NOAA NCEI ERSSTv5；NOAA CPC GODAS；Natural Earth 110m陆地边界（公共领域）。图件遵循明示的 AGU 风格：170 mm宽，Arial 8 pt标签、9 pt子图标记，600 dpi PNG及嵌入TrueType字体的PDF。图注在图外；电子版使用RGB。不同期刊的最终生产规范仍应以投稿指南为准。')
 for r in p.runs:r.font.size=Pt(10)
 markdown.append(p.text)
 for n in [1,2,3,5,6,8,11,12]:
  newpage();additem('h1',f'图件附录：图{n}');additem('fig',dict(number=n,caption=captions[n]))
  if n==5:
   ev=pd.read_csv(ROOT/'results/diagnostics/event_metrics.csv');er=[]
   for event in ['2015/16','2020-2023','2023/24']:
    for L in [3,6,9]:
     a=ev[(ev.model=='RF-EQ')&(ev['index']=='EMI')&(ev.lead==L)&(ev.event==event)].iloc[0];b=ev[(ev.model=='RF-EQ-NS')&(ev['index']=='EMI')&(ev.lead==L)&(ev.event==event)].iloc[0];er.append([event,L,int(a.N),f'{a.RMSE:.3f}',f'{b.RMSE:.3f}'])
   additem('table',dict(caption='附表A 典型时段 EMI 误差（℃）；短时段 ACC 易受样本数和相位影响，不作显著性结论。',headers=['时段','提前月','N','RF-EQ','RF-EQ-NS'],rows=er))
  if n==11:additem('p','2015/16和2023/24为常规 El Niño 比较时段，EMI并不等于 Niño3.4 的强度。2015/16窗口内 EMI 最大绝对异常仅约0.465 ℃；2023/24窗口可出现负 EMI。因而不能将图中的常规强暖事件直接解释为“正 EMI 极端事件”。2023年11月与暖中心位置的补充数据见 event_patterns.csv；三重 La Niña 时段误差见 event_metrics.csv。更早v1直接场模型的9个月EQ/NS误差为0.703/0.693 ℃，网格和月份已核对；其配置不同，仅作辅助参照。')
 for label,prefix,caption in [('S2','Supplement_S2_Kendall','补图S2 五类输入与未来 EMI 的训练期 Kendall tau-b。色标一致，199次循环移位后联合 BY-FDR 均未通过，图示为描述性空间相关，未作为模型输入掩膜。'),('S3','Supplement_S3_SPCA','补图S3 五类输入当前月在第一 HSIC-SPCA 方向上的系数。标准化和块归一化依据训练期计算；该地图展示统计投影载荷，不等同独立物理重要性。三个历史滞后的完整投影保存在模型对象中。')]:
  newpage();additem('h1',f'补充图件 {label}');p=paragraph('');p.paragraph_format.first_line_indent=0;p.paragraph_format.line_spacing=1;p.add_run().add_picture(str(ROOT/f'results/figures/{prefix}.png'),width=Cm(17));p.paragraph_format.keep_with_next=True;paragraph(caption,'Caption');markdown.extend([f'![补图{label}](../results/figures/{prefix}.png)',caption])
 doc.core_properties.title='赤道海气与南北半球副热带海温信息的 ENSO 预测研究';doc.core_properties.subject='标准EMI、RF/Ridge、HSIC-SPCA、时间外评价';doc.core_properties.author='课程报告（作者信息待填写）'
 doc.save(ROOT/'report/ENSO_RF_Research_Report.docx');(ROOT/'report/ENSO_RF_Research_Report.md').write_text('\n\n'.join(markdown)+'\n',encoding='utf-8')
 (ROOT/'report/figure_captions.md').write_text('\n\n'.join(captions.values())+'\n',encoding='utf-8')
 log.info('Saved full empirical DOCX and Markdown, eight planned main-text pages plus references/figure appendix')
if __name__=='__main__':main()
