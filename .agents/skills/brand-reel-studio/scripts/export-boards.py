"""Create a ZIP of one combined PNG per brand from a trusted studio release."""
from pathlib import Path
import argparse, io, shutil, subprocess, tempfile, zipfile, xml.etree.ElementTree as ET
from PIL import Image
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('release',type=Path)
p.add_argument('archive',type=Path)
args=p.parse_args()
if not shutil.which('inkscape'): p.error('Inkscape is required')
if args.archive.exists(): p.error('Choose a fresh archive path')
projects=[(d,sorted(d.glob('slide-*.svg'),key=lambda s:int(s.stem.split('-')[-1]))) for d in sorted(args.release.iterdir()) if d.is_dir()]
projects=[item for item in projects if item[1]]
if not projects: p.error('No generated brand directories')
sizes={}
with tempfile.TemporaryDirectory() as tmp:
 work=Path(tmp)
 with zipfile.ZipFile(work/'boards.zip','w') as z:
  for folder,slides in projects:
   dims={ET.parse(s).getroot().get('viewBox') for s in slides}
   if len(dims)!=1: raise ValueError('Slide sizes differ in '+folder.name)
   _,_,w,h=map(int,dims.pop().split())
   gap=24
   board=Image.new('RGB',(2*w+gap*3,((len(slides)+1)//2)*(h+gap)+gap),'#eaeaf0')
   for j,s in enumerate(slides):
    dest=work/('image%d.png'%j)
    subprocess.run(['inkscape',str(s.resolve()),'--export-area-page','--export-width='+str(w),'--export-height='+str(h),'--export-filename='+str(dest)],check=True)
    with Image.open(dest) as im:
     if im.size!=(w,h): raise ValueError(str(s))
     tile=im.convert('RGBA')
     board.paste(tile,(gap+j%2*(w+gap),gap+j//2*(h+gap)),tile)
    dest.unlink()
   raw=io.BytesIO()
   board.save(raw,'PNG')
   name=folder.name+'-Board.png'
   z.writestr(name,raw.getvalue())
   sizes[name]=board.size
 with zipfile.ZipFile(work/'boards.zip') as z:
  if z.testzip() or set(z.namelist())!=set(sizes):raise ValueError('Archive verification failed')
  for name,size in sizes.items():
   with Image.open(io.BytesIO(z.read(name))) as im:
    if im.size!=size:raise ValueError(name)
    im.verify()
 with args.archive.open('xb') as dest,(work/'boards.zip').open('rb') as src:shutil.copyfileobj(src,dest)
print('Verified',len(sizes),'boards in',args.archive)
