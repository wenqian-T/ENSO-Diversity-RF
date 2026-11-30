"""Restore journal-quality original figure PDFs after Word's200dpi PDF image export.

Word paragraph/caption layout remains untouched. Only the single figure image
draw per figure page is removed, then the verified original PDF is placed at its
exact bounding box. DOCX continues to contain the original600dpi PNG images.
"""
from common import *
from pypdf import PdfReader,PdfWriter,Transformation
import pypdfium2 as pdfium
from PIL import Image
import io

def main():
 path=ROOT/'report/ENSO_RF_Research_Report.pdf';reader=PdfReader(path);assert len(reader.pages)==19
 manifest=json.loads((ROOT/'results/figures/figure_manifest.json').read_text());names={d['number']:d['file'] for d in manifest}
 locations={4:4,5:10,6:7,7:9,10:1,11:2,12:3,13:5,14:6,15:8,16:11,17:12,18:'Supplement_S2_Kendall',19:'Supplement_S3_SPCA'}
 if (reader.metadata or {}).get('/JournalFigures')=='Original14figurePDFs':
  log.info('Report already contains original figure PDFs; no second overlay performed');return
 before=pdfium.PdfDocument(str(path));writer=PdfWriter();placements=[]
 for k,source_page in enumerate(reader.pages,1):
  writer.add_page(source_page);page=writer.pages[-1]
  if k in locations:
   images={name for name,ref in page['/Resources'].get('/XObject',{}).items() if ref.get_object().get('/Subtype')=='/Image'};draw=[]
   def visit(op,args,cm,tm):
    if op==b'Do' and args[0] in images:draw.append((args[0],cm.copy()))
   page.extract_text(visitor_operand_before=visit);assert len(draw)==1,(k,draw);name,matrix=draw[0];w,b,c,h,x,y=matrix;assert w>0 and h>0 and abs(b)+abs(c)<1e-8
   content=page.get_contents();content.operations=[(args,op) for args,op in content.operations if not(op==b'Do' and args[0]==name)];page.replace_contents(content)
   number=locations[k];filename=names[number] if isinstance(number,int) else number;source=PdfReader(ROOT/f'results/figures/{filename}.pdf');original=source.pages[0];fw=float(original.mediabox.width);fh=float(original.mediabox.height);assert abs(w/fw-1)<.002 and abs(h/fh-1)<.002
   page.merge_transformed_page(original,Transformation((w/fw,0,0,h/fh,x,y)),over=True,expand=False)
   placements.append({'page':k,'figure':filename,'bbox_points':[x,y,x+w,y+h],'scale':[w/fw,h/fh]})
 writer.add_metadata({'/Title':'ENSO RF Research Report','/JournalFigures':'Original14figurePDFs','/Producer':'Microsoft Word layout; original journal PDFs embedded using pypdf'})
 blob=io.BytesIO();writer.write(blob);after=pdfium.PdfDocument(blob.getvalue());qa=[]
 for item in placements:
  page=item['page']-1;scale=1.6;old=np.asarray(before[page].render(scale=scale).to_pil().convert('RGB'));new=np.asarray(after[page].render(scale=scale).to_pil().convert('RGB'));assert old.shape==new.shape
  x0,y0,x1,y1=item['bbox_points'];height=float(reader.pages[page].mediabox.height);mask=np.ones(old.shape[:2],bool);left=max(0,int(x0*scale)-4);right=min(old.shape[1],int(x1*scale)+5);top=max(0,int((height-y1)*scale)-4);bottom=min(old.shape[0],int((height-y0)*scale)+5);mask[top:bottom,left:right]=False
  diff=np.abs(old.astype(float)-new.astype(float));outside=float(diff[mask].mean());inside=float(diff[~mask].mean());assert outside<.01,(page,outside)
  qa.append({'page':page+1,'outside_figure_mean_absolute_pixel_change':outside,'inside_figure_mean_absolute_pixel_change':inside})
 before.close();after.close();path.write_bytes(blob.getvalue());dump('results/figures/report_embedding_QA.json',{'status':'passed','method':'Remove Word raster figure draw and merge original PDF at identical bounding box; captions/text unchanged','original_figure_PDFs':14,'text_and_lines':'vector, embedded TrueType fonts','grid_color_cells':'rasterized600dpi','DOCX_images':'original600dpiPNG','placements':placements,'pixel_regression':qa});log.info('Embedded14originalfigurePDFs; all text/caption pixels outside image boxes unchanged')
if __name__=='__main__':main()
