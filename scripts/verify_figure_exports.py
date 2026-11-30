"""Check all original figure dimensions, resolution, embedded fonts and text bounds.
Optionally pass a writable directory as first argument to render previews.
"""
from common import *
from pypdf import PdfReader
import pypdfium2 as pdfium
from PIL import Image
def main():
 out=Path(sys.argv[1]) if len(sys.argv)>1 else None
 if out:out.mkdir(parents=True,exist_ok=True)
 rows=[]
 for p in sorted((ROOT/'results/figures').glob('*.pdf')):
  doc=pdfium.PdfDocument(str(p));assert len(doc)==1;page=doc[0];w,h=page.get_size()
  if out:page.render(scale=2).to_pil().save(out/(p.stem+'.png'))
  text=page.get_textpage();outside=[]
  for k in range(text.count_chars()):
   char=text.get_text_range(k,1)
   if not char.strip():continue
   left,bottom,right,top=text.get_charbox(k)
   if left<-.5 or bottom<-.5 or right>w+.5 or top>h+.5:outside.append(char)
  im=Image.open(p.with_suffix('.png'));dpi=im.info.get('dpi',(0,0));fonts=[]
  for key,ref in PdfReader(p).pages[0]['/Resources'].get('/Font',{}).items():
   f=ref.get_object();desc=f.get('/DescendantFonts');ff=desc[0].get_object() if desc else f;fd=ff.get('/FontDescriptor');embedded=fd is not None and any(k in fd.get_object() for k in ['/FontFile','/FontFile2','/FontFile3']);fonts.append({'font':str(f.get('/BaseFont')),'embedded':embedded})
  assert abs(w/72*25.4-170)<.02 and h/72*25.4<=228.1;assert min(dpi)>599;assert all(f['embedded'] for f in fonts);assert not outside,(p.name,''.join(outside))
  rows.append({'file':p.name,'width_mm':w/72*25.4,'height_mm':h/72*25.4,'PNG_pixels':im.size,'PNG_dpi':dpi,'outside_characters':''.join(outside),'fonts':fonts})
 assert len(rows)==14;dump('results/figures/technical_QA.json',rows);log.info('All14journalfigureexports passed technical checks')
if __name__=='__main__':main()
