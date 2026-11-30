
"""Regenerate the final report's Figures 1–4 and S1 from frozen project files.

Final Word artwork can be exported exactly with export_final_submission.py.
This script independently redraws the figures and does not fit prediction models.
"""
import argparse
import ast
import csv
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from matplotlib import font_manager
from matplotlib.lines import Line2D
from matplotlib.colors import Normalize
from matplotlib.patches import FancyArrowPatch, Polygon, Rectangle
import numpy as np
from netCDF4 import Dataset, num2date
from shapefile import Reader


ROOT = Path(__file__).resolve().parents[1]
MODELS = ("Persistence", "Ridge-EQ", "RF-EQ", "RF-EQ-NS")
FIELD_MODELS = tuple(name + "-Pattern" for name in MODELS)
LEADS = (3, 6, 9)
LEVELS = np.linspace(-3, 3, 25)
LONS = (120, 200, 280)
LAT_LABELS = ("20°S", "0°", "20°N")
LON_LABELS = ("120°E", "160°W", "80°W")
NAVY, BLUE, EDGE = "#153867", "#5F9AC6", "#7899B0"
ORANGE, RED, GRAY = "#D96A25", "#B33848", "#767E85"
SHADES = ("#4371B2", "#2C7363", "#387E9D")


def style():
    available = {x.name for x in font_manager.fontManager.ttflist}
    plt.rcParams.update({"font.family": "Times New Roman" if "Times New Roman" in available else "STIXGeneral",
                         "font.size": 8.5, "mathtext.fontset": "stix", "pdf.fonttype": 42,
                         "svg.fonttype": "none", "axes.linewidth": .65, "axes.unicode_minus": False})


def values(var):
    return np.ma.asarray(var, dtype=float).filled(np.nan)


def months(var):
    return [x.strftime("%Y-%m") for x in
            num2date(var[:], var.units, getattr(var, "calendar", "standard"))]


class Project:
    def __init__(self, root):
        self.root = root
        self.config = json.loads((root / "config/experiment_config.json").read_text(encoding="utf-8"))
        if self.config["version"] != "standard_EMI_direct_index_v4_3_6_9months":
            raise ValueError("Unexpected experiment version")
        self.land = []
        shp = root / "data/naturalearth/ne_110m_land.shp"
        with Reader(str(shp)) as shp_file:
            for shape in shp_file.iterShapes():
                pts = np.array(shape.points)
                for first, last in zip(shape.parts, [*shape.parts[1:], len(pts)]):
                    poly = pts[first:last]
                    for shift in (0, 360):
                        lon = poly[:, 0] + shift
                        if lon.max() >= 116 and lon.min() <= 294:
                            self.land.append(np.c_[lon, poly[:, 1]])

    def nino_regions(self):
        source = (self.root / "scripts/02_prepare_data.py").read_text(encoding="utf-8-sig")
        func = next(n for n in ast.parse(source).body if isinstance(n, ast.FunctionDef) and n.name == "indices")
        node = next(n for n in func.body if isinstance(n, ast.Assign) and
                    any(isinstance(x, ast.Name) and x.id == "regions" for x in n.targets))
        return {ast.literal_eval(k): ast.literal_eval(v) for k, v in zip(node.value.keys, node.value.values) if k}

    def observed_fields(self):
        with Dataset("sst_pacific_anomaly.nc", memory=(self.root / "data/sst_pacific_anomaly.nc").read_bytes()) as ds:
            lat, lon = values(ds["lat"][:]), values(ds["lon"][:])
            yy, xx = (lat >= -20) & (lat <= 20), (lon >= 120) & (lon <= 280)
            return months(ds["time"]), lat[yy], lon[xx], values(ds["sst"][:, yy, xx])

    def predicted_fields(self):
        with Dataset("pattern_predictions.nc", memory=(self.root / "results/spatial_patterns/pattern_predictions.nc").read_bytes()) as ds:
            dates = [[x.strftime("%Y-%m") for x in num2date(ds["valid_time"][i], ds["valid_time"].units,
                       getattr(ds["valid_time"], "calendar", "standard"))] for i in range(len(LEADS))]
            available = list(ds["model"][:])
            at = [available.index(name) for name in FIELD_MODELS]
            assert tuple(ds["lead"][:]) == LEADS
            return dates, values(ds["lat"][:]), values(ds["lon"][:]), values(ds["SST_prediction"][at])


def save(fig, out, name):
    for ext in ("png", "pdf"):
        fig.savefig(out / f"{name}.{ext}", dpi=600, facecolor="white")
    plt.close(fig)


def map_axes(ax, land, extent=(120, 280, -20, 20), ticks=True):
    w, e, s, n = extent
    for xy in land:
        if xy[:, 0].min() <= e and xy[:, 0].max() >= w and xy[:, 1].min() <= n and xy[:, 1].max() >= s:
            ax.add_patch(Polygon(xy, fc="#E5E7E8", ec="#7F8992", lw=.37, zorder=4))
    ax.set(xlim=(w, e), ylim=(s, n), aspect="equal")
    ax.tick_params(length=2, width=.55, pad=1.5, labelsize=8)
    for spine in ax.spines.values():
        spine.set_zorder(10)
    if ticks:
        ax.set_xticks(LONS, LON_LABELS)
        ax.get_xticklabels()[0].set_ha("left")
        ax.get_xticklabels()[-1].set_ha("right")
        ax.set_yticks([-20, 0, 20], LAT_LABELS)
    else:
        ax.set_xticks([])
        ax.set_yticks([])
        ax.tick_params(which="both", length=0)


def bounds(ax, region, color, shade=0, style="-"):
    s, n, w, e = region
    ax.add_patch(Rectangle((w, s), e-w, n-s, fc=color if shade else "none", ec="none", alpha=shade, zorder=4.3))
    ax.add_patch(Rectangle((w, s), e-w, n-s, fc="none", ec=color, lw=1.03, ls=style, zorder=5))


def predictors(ax, project, ticks=False):
    map_axes(ax, project.land, (116, 294, -43, 43), ticks)
    if ticks:
        ax.set_xticks([120, 180, 240, 290], ["120°E", "180°", "120°W", "70°W"])
        ax.set_yticks([-40, -20, 0, 20, 40], ["40°S", "20°S", "0°", "20°N", "40°N"])
    ax.axhline(0, color="#BCC6CB", lw=.52, ls=":", zorder=3)
    for name, color, label in zip(("north", "eq_sst", "south"), SHADES,
                                  ("SST", r"SST + $\tau_x$ + $D_{20}$", "SST")):
        region = project.config["regions"][name]
        bounds(ax, region, color, .085)
        s, n, w, e = region
        ax.text((w+e)/2, (s+n)/2, label, color=color, weight="bold", ha="center",
                va="center", fontsize=8.5, zorder=7)


def figure_s1(project, out):
    fig, (a, b) = plt.subplots(1, 2, figsize=(7.01, 2.10))
    fig.subplots_adjust(left=.07, right=.976, bottom=.16, top=.90, wspace=.15)
    predictors(a, project, ticks=True)
    a.set_title("(a) Predictor domains", loc="left", fontsize=10, weight="bold", pad=4)
    map_axes(b, project.land, (116, 294, -43, 43))
    b.set_xticks([120, 180, 240, 290], ["120°E", "180°", "120°W", "70°W"])
    b.set_yticks([-40, -20, 0, 20, 40], ["40°S", "20°S", "0°", "20°N", "40°N"])
    b.set_title("(b) ENSO index regions", loc="left", fontsize=10, weight="bold", pad=4)
    b.axhline(0, color="#BCC6CB", lw=.52, ls=":", zorder=3)
    for name, region in project.config["EMI_regions"].items():
        bounds(b, region, RED, .075)
    for name, region in project.nino_regions().items():
        bounds(b, region, NAVY, .045, "-." if name == "Nino34" else "--")
    for label, x, y, at, color in (("EMI-C",137,28,20,RED),("EMI-A",192,19,10,RED),("EMI-B",270,-25,-15,RED),
                                   ("Niño4",169,-19,-5,NAVY),("Niño3",235,-20,-5,NAVY),("Niño3.4",215,-31,-5,NAVY)):
        b.plot((x, x), (at, y-np.sign(y-at)*3.7), lw=.55, color=color, zorder=6)
        b.text(x,y,label,ha="center",va="center",color=color,weight="bold",fontsize=8.1,zorder=7)
    save(fig, out, "FigS1_Study_Domains")


def diagram_box(ax, xy, w, h, edge=EDGE, fill="white", dash="-"):
    ax.add_patch(Rectangle(xy, w, h, ec=edge, fc=fill, lw=1, ls=dash))


def arrow(ax, start, end):
    ax.add_patch(FancyArrowPatch(start, end, arrowstyle="-|>", mutation_scale=8,
                                 color=NAVY, linewidth=1.05, shrinkA=0, shrinkB=0))


def diagram_text(ax, x, y, text, **kwargs):
    ax.text(x, y, text, **{"ha":"center","va":"center","fontsize":9, **kwargs})


def figure1(project, out):
    dates, lat, lon, predictions = project.predicted_fields()
    target = dates[0].index("2023-11")
    field = predictions[2,0,target]  # RF-EQ-Pattern at lead 3
    fig = plt.figure(figsize=(7.0, 5.84))
    ax = fig.add_axes([0,0,1,1], xlim=(0,100), ylim=(100,0))
    ax.set_axis_off()
    for y,h,title in [(4,25,"(a) Predictors and feature construction"),
                      (31,37,"(b) Random forest training"),
                      (69.3,28.4,"(c) Forecasting and reconstruction")]:
        diagram_box(ax,(4.6,y),90.0,h,"#282C30","none",(0,(4,3)))
        diagram_text(ax,7,y+3.4,title,ha="left",fontsize=11,color=ORANGE,weight="bold",style="italic")
    inset=fig.add_axes([.056,.752,.257,.151])
    predictors(inset,project)
    arrow(ax,(32,18),(42,18))
    diagram_text(ax,36.9,15.5,"EOF → PCs",weight="bold",style="italic")
    diagram_box(ax,(42.9,9.4),50.1,17.3,dash=":")
    ax.plot([68,68],[14,25.3],lw=.7,ls=":",c=EDGE)
    diagram_text(ax,68,12,"Training pairs",weight="bold",style="italic",fontsize=10.3)
    for x,items in ((55.4,("Input features",r"$X(t)$","PCs at t−2, t−1, t","2 seasonal features")),
                    (80.5,("Observed targets",r"$y_k(t+L)$","EMI, Niño3, Niño4","L = 3, 6, 9 months"))):
        for i,label in enumerate(items):
            diagram_text(ax,x,15.1+i*2.8,label,weight="bold" if i<2 else "normal",style="italic")
    diagram_text(ax,50,38.6,"Bootstrap sampling",weight="bold",style="italic",fontsize=11)
    for x,name in [(23.5,"1"),(50,"2"),(76.5,"N")]:
        ax.plot([50,x],[41,44],c=GRAY,lw=1.05)
        diagram_text(ax,x,47,f"Tree {name}",weight="bold",style="italic",fontsize=10)
        diagram_box(ax,(x-2.4,49.5),4.8,2.4,NAVY,NAVY)
        for dx in (-4.6,4.6):
            ax.plot([x,x,x+dx,x+dx],[51.9,53,53,55],c=BLUE,lw=1.3)
            diagram_box(ax,(x+dx-1.8,55),3.6,2.0,BLUE,BLUE)
            for dy in (-2.4,2.4):
                ax.plot([x+dx,x+dx,x+dx+dy,x+dx+dy],[57,58.2,58.2,60],c=BLUE,lw=1.05)
                diagram_box(ax,(x+dx+dy-1.1,59.8),2.2,1.7,NAVY,NAVY)
        ax.plot([x,50],[62.5,64.6],c=GRAY,lw=1.05)
    diagram_text(ax,64.4,52,"…",weight="bold",fontsize=11)
    diagram_text(ax,50,66.5,"Averaging",weight="bold",style="italic",fontsize=10)
    diagram_box(ax,(6.7,78.2),15.4,9.0,dash=":")
    diagram_text(ax,14.4,81,"Test features",style="italic")
    diagram_text(ax,14.4,84,r"$X(t)$",style="italic")
    ax.plot([22.1,24,24],[82.7,82.7,79],c=NAVY,lw=1)
    ax.plot([24,24],[82.7,87],c=NAVY,lw=1)
    for i,L in enumerate(LEADS):
        y=76.9+i*4.0
        diagram_box(ax,(25,y),14.7,3.5,BLUE,"#E1ECF7")
        diagram_text(ax,32.3,y+1.75,f"RF: L = {L}",color=NAVY,style="italic")
        ax.plot([24,25],[y+1.75,y+1.75],c=NAVY,lw=1)
        ax.plot([39.7,41],[y+1.75,y+1.75],c=GRAY,lw=.8)
    ax.plot([41,41],[78.65,86.65],c=GRAY,lw=.8)
    arrow(ax,(41,82.65),(42.6,82.65))
    diagram_box(ax,(42.7,78),19.5,9.5,dash=":")
    diagram_text(ax,52.4,81.1,"Predicted ENSO\nindices",color=NAVY,weight="bold",style="italic")
    diagram_text(ax,52.4,85,"EMI, Niño3, Niño4",color=NAVY,style="italic")
    ax.plot([62.2,63.8,63.8],[82.6,82.6,76.5],c=NAVY,lw=1.08)
    arrow(ax,(63.8,76.5),(69.7,76.5))
    diagram_text(ax,80.6,76.5,"Fixed OLS reconstruction",weight="bold",style="italic",fontsize=10)
    arrow(ax,(80.6,78.8),(80.6,83.1))
    m=fig.add_axes([.672,.078,.275,.082])
    m.pcolormesh(lon,lat,field,cmap="RdBu_r",norm=Normalize(-3.5,3.5),shading="nearest",rasterized=True)
    map_axes(m,project.land,ticks=False)
    diagram_text(ax,81,95,"Reconstructed SST anomaly",style="italic")
    save(fig,out,"Fig01_RF_Framework")


def scatter_density(x, y):
    """Gaussian KDE with Scott bandwidth. Its colors are for display only."""
    xy = np.stack([x, y])
    cov = np.cov(xy) * (len(x) ** (-1/3))
    delta = xy.T[:, None, :] - xy.T[None, :, :]
    quad = np.einsum("ijk,kl,ijl->ij", delta, np.linalg.inv(cov), delta)
    return np.exp(-quad/2).mean(axis=1) / (2*np.pi*np.sqrt(np.linalg.det(cov)))


def figure2(project,out):
    pairs = []
    ref_path = project.root/"results/metrics/index_metrics.csv"
    with ref_path.open(encoding="utf-8-sig",newline="") as f:
        reference={(int(r["lead"]),r["model"]):r for r in csv.DictReader(f)
                   if r["target"]=="EMI" and r["split"]=="test"}
    for lead in LEADS:
        for model in MODELS:
            file = project.root/f"results/predictions/{model}_EMI_L{lead}_test.npz"
            with np.load(file) as d:
                x,y=d["obs"],d["pred"]
                assert np.all(d["target"]-d["init"]==lead)
            mse=np.mean((y-x)**2)
            r,mae,rmse=np.corrcoef(x,y)[0,1],np.mean(abs(y-x)),np.sqrt(mse)
            ref=reference[(lead,model)]
            np.testing.assert_allclose([r,mae,rmse],[float(ref[k]) for k in ("ACC","MAE","RMSE")],atol=1e-8)
            pairs.append((x,y,scatter_density(x,y),r,mse,mae,rmse,lead,model))
    fig,axs=plt.subplots(3,4,figsize=(7.01,6.0))
    fig.subplots_adjust(left=.067,bottom=.15,right=.985,top=.928,wspace=.09,hspace=.12)
    dmax=max(d[2].max() for d in pairs)
    norm=Normalize(0,100)
    for i,(ax,(x,y,den,r,mse,mae,rmse,lead,model)) in enumerate(zip(axs.flat,pairs)):
        order=np.argsort(den)
        ax.scatter(x[order],y[order],c=100*den[order]/dmax,s=17,edgecolors="none",cmap="Spectral_r",norm=norm)
        ax.plot([-1.1,1.1],[-1.1,1.1],"k--",lw=.8)
        span=np.array([x.min(),x.max()]); ax.plot(span,np.polyval(np.polyfit(x,y,1),span),c="#d92420",lw=.9)
        ax.text(.035,.97,f"({chr(97+i)}) {model}\nLead {lead} months",transform=ax.transAxes,va="top")
        ax.text(.974,.05,f"R = {r:.3f}\nMSE = {mse:.3f}\nMAE = {mae:.3f}\nRMSE = {rmse:.3f}",
                transform=ax.transAxes,ha="right",va="bottom",fontsize=8,
                bbox={"fc":"white","ec":"none","alpha":.8,"pad":.3})
        ax.set(xlim=(-1.1,1.1),ylim=(-1.1,1.1),aspect="equal")
        tick=[-1,-.5,0,.5,1]
        ax.set_xticks(tick, [f"{v:g}" for v in tick] if i>=8 else [])
        ax.set_yticks(tick, [f"{v:g}" for v in tick] if i%4==0 else [])
        ax.tick_params(length=2,pad=1.5)
        if i%4==0: ax.set_ylabel("Predicted EMI (°C)",labelpad=2)
        if i>=8: ax.set_xlabel("Observed EMI (°C)",labelpad=2)
    fig.legend([Line2D([],[],c="black",ls="--"),Line2D([],[],c="#d92420")],
               ["1:1 line","Least-squares fit"],ncol=2,loc="upper center",frameon=False)
    cbar=fig.colorbar(plt.cm.ScalarMappable(norm=norm,cmap="Spectral_r"),cax=fig.add_axes([.18,.065,.69,.017]),orientation="horizontal")
    cbar.set_label("Relative scatter density")
    save(fig,out,"Fig02_EMI_Prediction_Skill")


def pcc(pred,obs,lat):
    mask=np.isfinite(pred)&np.isfinite(obs)
    w=np.broadcast_to(np.cos(np.deg2rad(lat))[:,None],obs.shape)[mask]
    x,y=pred[mask],obs[mask]
    x=x-np.average(x,weights=w); y=y-np.average(y,weights=w)
    return np.sum(w*x*y)/np.sqrt(np.sum(w*x*x)*np.sum(w*y*y))


def figure3(project,out):
    obs_months,lat,lon,obs=project.observed_fields()
    valid,lat2,lon2,fields=project.predicted_fields()
    np.testing.assert_array_equal(lat,lat2); np.testing.assert_array_equal(lon,lon2)
    month="2023-11"
    o=obs[obs_months.index(month)]
    with (project.root/"results/spatial_patterns/event_patterns.csv").open(encoding="utf-8-sig",newline="") as f:
        scores={(row["model"],int(row["lead"])):float(row["PCC"]) for row in csv.DictReader(f) if row["date"].startswith(month)}
    fig,axs=plt.subplots(5,3,figsize=(7.01,4.86))
    fig.subplots_adjust(left=.062,bottom=.154,right=.976,top=.94,hspace=.55,wspace=.25)
    for i, ax in enumerate(axs.flat):
        row,col=divmod(i,3)
        field=o if row==0 else fields[row-1,col,valid[col].index(month)]
        cf=ax.contourf(lon,lat,field,levels=LEVELS,cmap="RdBu_r",extend="both")
        ax.contour(lon,lat,field,levels=[-2,-1,0,1,2],colors="#7E7372",linewidths=.26,alpha=.35)
        map_axes(ax,project.land)
        ax.set_title(f"({chr(97+i)}) "+("Observed" if row==0 else MODELS[row-1]),loc="left",pad=2.6)
        if row==0:
            tag=f"{LEADS[col]} months"
        else:
            score=pcc(field,o,lat)
            assert abs(score-scores[(FIELD_MODELS[row-1],LEADS[col])])<1e-6
            tag=f"PCC = {score:.2f}"
        ax.set_title(tag,loc="right",pad=2.6,fontsize=8.4)
    bar=fig.colorbar(cf,cax=fig.add_axes([.24,.082,.55,.017]),orientation="horizontal",ticks=range(-3,4))
    bar.set_label("SST anomaly (°C)")
    save(fig,out,"Fig03_Nov2023_SST_Anomalies")


def equatorial_mean(fields,lat):
    use=(lat>=-5)&(lat<=5)
    x=fields[...,use,:]
    w=np.cos(np.deg2rad(lat[use]))[:,None]
    return np.divide(np.nansum(x*w,axis=-2), np.sum(np.isfinite(x)*w,axis=-2),
                     out=np.full(x.shape[:-2]+(x.shape[-1],),np.nan),
                     where=np.sum(np.isfinite(x)*w,axis=-2)>0)


def figure4(project,out):
    obs_months,lat,lon,obs=project.observed_fields()
    valid,lat2,lon2,fields=project.predicted_fields()
    np.testing.assert_array_equal(lat,lat2); np.testing.assert_array_equal(lon,lon2)
    time=[m for m in obs_months if "2015-01"<=m<="2024-12"]
    x=mdates.date2num([np.datetime64(m+"-01") for m in time])
    observed=equatorial_mean(obs[[obs_months.index(m) for m in time]],lat)
    predicted=equatorial_mean(fields,lat)
    fig,axs=plt.subplots(3,5,figsize=(7.01,6.75),sharex=False,sharey=False)
    fig.subplots_adjust(left=.08,bottom=.11,right=.987,top=.965,wspace=.43,hspace=.24)
    ticks=mdates.date2num([np.datetime64(f"{y}-01-01") for y in range(2015,2025)])
    for i,ax in enumerate(axs.flat):
        row,col=divmod(i,5)
        if col==0:
            field=observed
        else:
            field=np.full_like(observed,np.nan)
            lookup={m:k for k,m in enumerate(valid[row])}
            for k,m in enumerate(time):
                if m in lookup:
                    field[k]=predicted[col-1,row,lookup[m]]
        cf=ax.contourf(lon,x,field,levels=LEVELS,cmap="RdBu_r",extend="both")
        ax.contour(lon,x,field,levels=[-2,-1,0,1,2],colors="#817875",linewidths=.28,alpha=.4)
        ax.set(xlim=(120,280),ylim=(x[0],x[-1]))
        ax.set_xticks(LONS,LON_LABELS)
        ax.get_xticklabels()[0].set_ha("left")
        ax.get_xticklabels()[-1].set_ha("right")
        ax.set_yticks(ticks,[str(y) for y in range(2015,2025)])
        ax.tick_params(length=1.7,pad=1,labelsize=7.6)
        ax.set_title(f"({chr(97+i)}) "+("Observed" if col==0 else MODELS[col-1]),loc="left",fontsize=8.0,pad=2.6)
        if col==0: ax.set_ylabel(f"Lead {LEADS[row]} months",labelpad=1)
    bar=fig.colorbar(cf,cax=fig.add_axes([.25,.058,.49,.015]),orientation="horizontal",ticks=range(-3,4))
    bar.set_label("SST anomaly (°C)")
    save(fig,out,"Fig04_Equatorial_SST_Evolution")


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project",type=Path,default=ROOT)
    parser.add_argument("--out",type=Path)
    parser.add_argument("--figure",nargs="+",choices=["1","2","3","4","S1"],default=["1","2","3","4","S1"])
    args=parser.parse_args()
    out=args.out or args.project/"report/reproduced/figures"
    out.mkdir(parents=True,exist_ok=True)
    style()
    p=Project(args.project)
    funcs={"1":figure1,"2":figure2,"3":figure3,"4":figure4,"S1":figure_s1}
    for n in args.figure:
        funcs[n](p,out)
        print(f"Figure {n}: {out}")


if __name__=="__main__":
    main()


