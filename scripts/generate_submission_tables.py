
"""Rebuild the final report Table 1 and the six S1–S3 CSVs from archived results."""
import argparse
import csv
import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
LEADS = (3, 6, 9)
GROUPS = ("EQ", "EQ-NS")
FIELDS = (("eq_sst", "赤道 SST"), ("eq_taux", "赤道 τx"), ("eq_d20", "赤道 D20"),
          ("north", "北半球副热带SST"), ("south", "南半球副热带SST"))
RF_COLUMNS = (
    "目标", "因子组", "模型", "提前期\n(月)", "树数", "最大\n深度",
    "最小叶\n样本数", "最小分裂\n样本数", "候选特征\nmax_features", "Ridge\nα", "CV RMSE\n（℃）",
)


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def rows(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def write(directory, name, headings, data):
    with (directory / name).open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(headings)
        writer.writerows(data)


def lat(v):
    return f"{abs(v):g}°{'S' if v < 0 else 'N'}" if v else "0°"


def lon(v):
    return f"{360-v:g}°W" if v > 180 else f"{v:g}°E" if v < 180 else "180°"


def eof_table(root, out, cfg, final_year):
    dimensions = {r["variable"]: r for r in rows(root / "results/eof/dimensions.csv")
                  if int(r["train_end"]) == final_year}
    out_rows = []
    for key, name in FIELDS:
        s, n, w, e = cfg["regions"][key]
        row = dimensions[key]
        k = int(row["K"])
        out_rows.append([name, f"{lat(s)}–{lat(n)}，{lon(w)}–{lon(e)}",
                         k, f'{100*float(row["variance"]):.2f}', k*cfg["history"]])
    write(out, "Table_S1_EOF.csv",
          ["预测变量","空间范围","保留 EOF模态数","累计解释方差（%）","历史 PC\n特征数"], out_rows)


def sample_tables(root, out, cfg, final):
    counts = {row["model"]: row for row in rows(root/"results/data_check/fold_samples.csv")}
    origin = cfg["period"][0]
    def span(values): return "–".join(map(str, values))
    folds = []
    for i, (end, start_val, end_val) in enumerate(final["inner"], 1):
        found = [counts[f"RF_EQ_EMI_L{lead}_F{end}"] for lead in LEADS]
        folds.append([f"Fold {i}",span([origin,end]),span([start_val,end_val]),
                      " / ".join(r["train_N"] for r in found), " / ".join(r["validation_N"] for r in found)])
    write(out, "Table_S2a_Expanding_Window.csv",
          ["交叉验证","训练期","验证期","训练样本数\n（3 / 6 / 9 个月）","验证样本数\n（3 / 6 / 9 个月）"], folds)

    def format_month(idx):
        years,month=divmod(int(idx),12)
        return f"{origin+years}.{month+1:02d}"

    sizes, coverage = [], []
    for split,title,years in (("train","Training",[origin,final["end"]]),
                              ("validation","Validation",final["validation"]),
                              ("test","Testing",cfg["test"])):
        line=[title,span(years)]
        for lead in LEADS:
            with np.load(root/f"results/predictions/RF-EQ_EMI_L{lead}_{split}.npz") as z:
                target=z["target"]
                assert np.all(target-z["init"]==lead)
                line.append(len(target))
                if split=="test":
                    coverage.append([lead,format_month(target.min()),format_month(target.max()),len(target)])
        sizes.append(line)
    write(out, "Table_S2b_Final_Splits.csv",["数据集","时间范围","3 个月","6 个月","9 个月"],sizes)
    write(out, "Table_S2c_Test_Target_Months.csv",["提前期（月）","首个预测目标月","最后预测目标月","有效样本数"],coverage)


def hyperparameter_tables(root, out, final_year):
    for filename, targets in (("Table_S3a_EMI_Hyperparameters.csv",("EMI",)),
                               ("Table_S3b_Nino3_Nino4_Hyperparameters.csv",("Nino3","Nino4"))):
        out_rows=[]
        for target in targets:
            for kind,groups in (("RF",GROUPS),("Ridge",("EQ",))):
                for group in groups:
                    for lead in LEADS:
                        record=read_json(root/f"results/models/{kind}_{group}_{target}_L{lead}_F{final_year}.json")
                        param=record["params"]
                        if kind=="RF":
                            columns=[record["trees"],str(param["max_depth"]),param["min_samples_leaf"],
                                     param["min_samples_split"],param["max_features"],"—"]
                        else:
                            columns=["—"]*5+[f'{param["alpha"]:g}']
                        out_rows.append([target.replace("Nino","Niño"),group,kind,lead,*columns,
                                         f'{record["training_CV_RMSE"]:.3f}'])
        write(out,filename,RF_COLUMNS,out_rows)


def results_table(root, out):
    models=("Ridge-EQ","RF-EQ","RF-EQ-NS")
    metrics={(r["model"],int(r["lead"]),r["split"]):float(r["RMSE"])
             for r in rows(root/"results/metrics/index_metrics.csv") if r["target"]=="EMI"}
    out_rows=[[l, *[" / ".join(f"{metrics[(m,l,s)]:.2f}" for s in ("train","test")) for m in models]]
              for l in LEADS]
    write(out,"Table_01_EMI_Train_Test_RMSE.csv",["提前期（月）",*models],out_rows)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project",type=Path,default=ROOT)
    parser.add_argument("--out",type=Path)
    args=parser.parse_args()
    out=args.out or args.project/"report/reproduced/tables"
    out.mkdir(parents=True,exist_ok=True)
    cfg=read_json(args.project/"config/experiment_config.json")
    assert tuple(cfg["leads"])==LEADS
    final=cfg["folds"][-1]
    results_table(args.project,out)
    eof_table(args.project,out,cfg,final["end"])
    sample_tables(args.project,out,cfg,final)
    hyperparameter_tables(args.project,out,final["end"])
    print(f"Generated Table 1 and six supplementary CSVs: {out}")


if __name__=="__main__":
    main()

