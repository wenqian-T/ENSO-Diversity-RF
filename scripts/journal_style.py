"""AGU-sized scientific graphics: exact170mm canvas,8pt labels,600dpi and vector PDF."""
from common import *
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import Rectangle,FancyArrowPatch
from matplotlib.ticker import MaxNLocator
import cartopy.crs as ccrs
from cartopy.io import shapereader
from cartopy.mpl.ticker import LongitudeFormatter,LatitudeFormatter
FONT=font_manager.findfont(font_manager.FontProperties(family='Arial'),fallback_to_default=False)
plt.rcParams.update({'font.family':'Arial','font.size':8,'axes.labelsize':8,'axes.titlesize':8,'xtick.labelsize':8,'ytick.labelsize':8,'legend.fontsize':8,'figure.titlesize':9,'axes.linewidth':.6,'lines.linewidth':.8,'lines.markersize':3.5,'xtick.major.width':.6,'ytick.major.width':.6,'xtick.major.size':2.5,'ytick.major.size':2.5,'axes.spines.top':False,'axes.spines.right':False,'pdf.fonttype':42,'ps.fonttype':42,'savefig.dpi':600,'figure.dpi':120,'axes.unicode_minus':False,'figure.facecolor':'white','savefig.facecolor':'white','mathtext.fontset':'stixsans','legend.frameon':False})
PC=ccrs.PlateCarree();PACIFIC=ccrs.PlateCarree(central_longitude=180)
LAND=list(shapereader.Reader(str(ROOT/'data/naturalearth/ne_110m_land.shp')).geometries())
COLORS={'Observed':'#111111','Climatology':'#b3b3b3','Persistence':'#777777','Ridge-EQ':'#0072B2','RF-EQ':'#D55E00','Ridge-EQ-NS':'#56B4E9','RF-EQ-NS':'#009E73','SPCA-RF-EQ':'#CC79A7','SPCA-RF-EQ-NS':'#E69F00'}
MANIFEST=[]

def figure(height_mm,nrows=1,ncols=1,**kw):
    return plt.subplots(nrows,ncols,figsize=(170/25.4,height_mm/25.4),layout='constrained',**kw)
def panel(ax,letter,title):
    ax.text(0,1.04,f'({letter}) {title}',transform=ax.transAxes,ha='left',va='bottom',fontsize=9,fontweight='bold',clip_on=False)
def map_axis(ax,extent,labels=True):
    west,east,south,north=extent;ax.set_extent(extent,crs=PC);ax.add_geometries(LAND,crs=PC,facecolor='#e5e5e5',edgecolor='#555555',linewidth=.4,zorder=3)
    xt=[v for v in [120,160,180,200,240,280] if west<=v<=east]
    if len(xt)>5:xt=[v for v in xt if v!=180]
    yt=[0] if north-south<=12 else [south,north]
    ax.set_xticks(xt,crs=PC);ax.set_yticks(yt,crs=PC);ax.xaxis.set_major_formatter(LongitudeFormatter(degree_symbol='°'));ax.yaxis.set_major_formatter(LatitudeFormatter(degree_symbol='°'));ax.tick_params(pad=2)
    if not labels:ax.set_yticklabels([])
    return ax
def map_plot(ax,lon,lat,data,limit=1,cmap='RdBu_r',extent=None,labels=True):
    h=ax.pcolormesh(lon,lat,data,cmap=cmap,vmin=-limit if cmap=='RdBu_r' else 0,vmax=limit,transform=PC,shading='auto',rasterized=True,zorder=1)
    map_axis(ax,extent or [float(np.min(lon)),float(np.max(lon)),float(np.min(lat)),float(np.max(lat))],labels);return h
def colorbar(fig,h,axes,label,**kw):
    cb=fig.colorbar(h,ax=axes,orientation='horizontal',fraction=.05,pad=.05,aspect=35,**kw);cb.set_label(label,fontsize=8);cb.ax.tick_params(labelsize=8,width=.6,length=2);cb.outline.set_linewidth(.6);return cb
def save(fig,number,name,sources):
    filename=f'Figure{number:02d}_{name}';fig.savefig(ROOT/f'results/figures/{filename}.png',dpi=600);fig.savefig(ROOT/f'results/figures/{filename}.pdf');MANIFEST.append({'number':number,'name':name,'file':filename,'width_mm':170,'height_mm':fig.get_figheight()*25.4,'font':'Arial','minimum_label_font_pt':8,'PNG_dpi':600,'PDF_fonttype':42,'sources':sources});plt.close(fig)
def style_metadata():
    dump('results/figures/figure_manifest.json',MANIFEST)
    dump('results/figures/figure_style.json',{'reference':'https://www.agu.org/publications/authors/journals/text-graphics-requirements','width_mm':170,'max_height_mm':228,'font':'Arial','font_file':FONT,'label_font_pt':8,'panel_font_pt':9,'PNG_dpi':600,'PDF':'Embedded TrueType fonts, vector text/lines/coastlines; gridded cells rasterized at600dpi','caption':'outside graphic, no FigureN text inside the artwork','color':'RGB for electronic files; perceptually ordered/blue-red maps, colorblind-friendly model palette','geography':'Natural Earth110m land, public domain, official download https://naturalearth.s3.amazonaws.com/110m_physical/ne_110m_land.zip; PlateCarree centered180E','interpretation':'Journal-specific final production settings vary; this package follows an explicitly documented AGU-style scientific graphics standard.'})
