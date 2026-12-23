"""Assemble reviewed, locally authored brand projects. Python 3.9+."""
from pathlib import Path
import hashlib,math,argparse,base64,html,json,re,zipfile,xml.etree.ElementTree as ET
A=Path(__file__).resolve().parents[1]/'assets'
def check(value,message):
 if not value: raise ValueError(message)
def clean(text):
 return html.escape(str(text),quote=True)
def normalize(s):
 root=ET.fromstring(s)
 check(root.tag=='{http://www.w3.org/2000/svg}svg','Use an SVG namespace')
 check(re.fullmatch(r'0 0 [1-9]\d* [1-9]\d*',root.get('viewBox','')),'Use viewBox="0 0 W H" with positive integers')
 for el in root.iter():
  check(el.tag.split('}')[-1].lower() not in ['script','foreignobject','iframe'],'No active SVG')
  for k,v in el.attrib.items():
   key=k.split('}')[-1].lower()
   check(not key.startswith('on') and (key not in ['href','src'] or v.startswith(('#','data:image/'))),'Use local SVG assets')
 root.attrib.pop('width',None);root.attrib.pop('height',None)
 ET.register_namespace('','http://www.w3.org/2000/svg')
 return ET.tostring(root,encoding='unicode')
def fit_logo(source,kind,box=None):
 import io,shutil,subprocess
 root=ET.fromstring(source)
 _,_,w,h=map(float,root.get('viewBox').split())
 if box is None and shutil.which('inkscape'):
  try:
   from PIL import Image
   result=subprocess.run(['inkscape','--pipe','--export-area-page','--export-width=1536','--export-type=png','--export-filename=-'],input=source.replace('CURRENT_INK','#000000').encode(),stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=20,check=True)
   im=Image.open(io.BytesIO(result.stdout)).convert('RGBA')
   x1,y1,x2,y2=im.getchannel('A').getbbox()
   box=(x1*w/im.width,y1*h/im.height,x2*w/im.width,y2*h/im.height)
  except Exception as exc: print('Check logo bounds manually:',exc)
 x1,y1,x2,y2=box or (0,0,w,h)
 dw,dh=x2-x1,y2-y1
 if kind=='signature':
  margin=dh*.25
  height=round(1024*(dh+2*margin)/(dw+2*margin))
  scale=.9*min(1024/(dw+2*margin),height/(dh+2*margin))
 else:
  height=1024
  scale=1024*(.702 if kind=='icon' else .612)/max(dw,dh)
 dx=512-scale*(x1+x2)/2
 dy=height/2-scale*(y1+y2)/2
 inner=source.replace('<svg ',f'<svg width="{w:g}" height="{h:g}" ',1)
 return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1024 {height}"><g transform="translate({dx:.7f} {dy:.7f}) scale({scale:.9f})">{inner}</g></svg>'

def build(folder,out):
 def read(name):
  p=(folder/name).resolve()
  check(folder.resolve() in p.parents,'File outside project')
  return p.read_text(encoding='utf-8')
 m=json.loads(read('brand.json'))
 b={k:clean(m[k]) for k in ('name','tag','summary','font','headline','weights')}
 slug=re.sub(r'[^\w-]+','-',m['name']).strip('-')
 check(slug and not (out/slug).exists(),'Use unique brand names and a fresh output directory')
 dest=out/slug;dest.mkdir(parents=True)
 def color(v):
  check(re.fullmatch('#[0-9a-fA-F]{6}',v),'Expected #RRGGBB')
  return v
 b.update({k:color(m[k]) for k in ('main','ink','onLight','onDark')})
 b['colors']=[[clean(k),color(v)[1:]] for k,v in m['colors'].items()]
 check(b['main'].lower() in [v.lower() for v in m['colors'].values()],'Primary absent from palette')
 b['fontUrl']=clean(m.get('fontUrl','')).replace('&amp;','&')
 css=read('fonts.css') if (folder/'fonts.css').exists() else ''
 check('@import' not in css and '</style' not in css.lower() and not re.search(r'url\((?!data:)',css),'Embed fonts as data URLs')
 b['css']=css
 b['audio']=''
 if m.get('audio'):
  audio=(folder/m['audio']).resolve()
  check(folder.resolve() in audio.parents and audio.suffix.lower() in ['.wav','.mp3'],'Expected a local WAV or MP3')
  b['audio']='data:audio/'+('wav' if audio.suffix.lower()=='.wav' else 'mpeg')+';base64,'+base64.b64encode(audio.read_bytes()).decode()
 b['logos']=[];b['exports']=[]
 for k in ['symbol','signature','icon']:
  s=normalize(read(k+'.svg'))
  if k!='icon':check('CURRENT_INK' in s,'Use CURRENT_INK for recolorable artwork')
  b['logos'].append(s)
  s=fit_logo(s,k);b['exports'].append(s)
  height=ET.fromstring(s).get('viewBox').split()[-1]
  s=s.replace('<svg ',f'<svg width="1024" height="{height}" ',1)
  (dest/(k+'.svg')).write_text(s.replace('CURRENT_INK',b['onLight']),encoding='utf-8')
 b['slides']=[];b['slideNames']=[]
 for label,path in m['slides'].items():
  s=normalize(read(path)); b['slides'].append(s);b['slideNames'].append(clean(label))
  (dest/('slide-%02d.svg'%len(b['slides']))).write_text(s.replace('>','><style>'+css+'</style>',1),encoding='utf-8')
 check(len({ET.fromstring(slide).get('viewBox') for slide in b['slides']})==1,'Use the same slide dimensions within each brand')
 b['duration']=d=float(m['duration'])
 check(math.isfinite(d) and d>0 and b['slides'] and m['stills'],'Check duration, slides and stills')
 b['times']=list(m['stills'].values());b['labels']=list(map(clean,m['stills']))
 check(all(0<=t<d for t in b['times']),'Still outside timeline')
 src=read('motion.js')
 check('</script' not in src.lower(),'Escape closing script tags')
 engine='(()=>{\n'+src+'\nreturn frame})()'
 reel=(A/'reel.html').read_text().replace('REEL_TITLE',b['name']).replace('REEL_LENGTH',str(d)).replace('REEL_CSS',css).replace('REEL_ENGINE',engine)
 if m.get('approvedReel'):
  path=(folder/m['approvedReel']).resolve()
  check(folder.resolve() in path.parents and path.suffix.lower()=='.html','Expected local approved HTML')
  raw=path.read_bytes()
  check(hashlib.sha256(raw).hexdigest()==m.get('approvedSHA256'),'Check approved reel hash')
 elif b['audio']:
  raw=reel.replace('</main>',"</main><audio loop preload=none></audio><button id=audioToggle style='position:fixed;right:12px;bottom:12px;padding:8px;border-radius:12px'>Sound off</button>").replace('function paint(t)',"""const music=document.querySelector('audio'),btn=document.querySelector('#audioToggle')
music.src='"""+b['audio']+"""'
let audible=false
btn.onclick=async()=>{btn.blur();if(audible){music.pause();audible=false}else{music.currentTime=time;await music.play();audible=true;paused=exporting=false}btn.textContent=audible?'Sound on':'Sound off'}
function paint(t)""").replace('time=(time+', 'time=audible?music.currentTime:(time+').replace('stage.onclick=toggle','stage.onclick=toggle').replace('exporting=true;','music.pause();exporting=true;').replace('exporting=false;prev=', 'exporting=false;if(audible){music.currentTime=time;paused?music.pause():music.play()}prev=').encode()
 else: raw=reel.encode()
 b['reel']=base64.b64encode(raw).decode()
 (dest/(slug+'-Motion.html')).write_bytes(raw)
 for license in folder.glob('OFL*.txt'):(dest/license.name).write_bytes(license.read_bytes())
 return b,engine
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('folders',nargs='+',type=Path);p.add_argument('-o',required=True,type=Path)
 a=p.parse_args();out=a.o
 check(not out.exists(),'Choose a new output folder')
 template=(A/'studio.html').read_text(encoding='utf-8')
 check(hashlib.sha256(template.encode()).hexdigest()=='e68f8f3064f76ef95efb5b37ac2e56c044a33921ee440633f33981a1ad7375f6','Studio UI differs from approved shell. Restore assets/studio.html from the package.')
 brands,engines=zip(*(build(f,out) for f in a.folders))
 notices='\n'.join(clean(f.read_text(encoding="utf-8")) for folder in a.folders for f in folder.glob("OFL*.txt"))
 values={'FONT_NOTICES':notices,'BRAND_DATA':json.dumps(brands).replace('<','\\u003c'),'CORE_DATA':',\n'.join(engines)}
 page=re.sub('FONT_NOTICES|BRAND_DATA|CORE_DATA',lambda m:values[m.group()],template)
 (out/'Brand-Studio.html').write_text(page,encoding='utf-8')
 with zipfile.ZipFile(str(out)+'.zip','x',zipfile.ZIP_DEFLATED) as z:
  for f in out.rglob('*'):
   if f.is_file():z.write(f,f.relative_to(out))
 print(out/'Brand-Studio.html')
