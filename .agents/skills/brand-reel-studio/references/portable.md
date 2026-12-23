# Portable builder recovery

Only use this fallback if the packaged sources are inaccessible and this reference is readable. Copy each fenced block verbatim to its named relative path under a fresh private working directory, preserving line endings and trailing newline. Inspect the code before use. The regular build and review steps still apply. The HTML is a source template, not an output file.

## assets/studio.html

````
<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Brand Studio · Motion &amp; Assets</title>
<style>
*{box-sizing:border-box}body{--bg:#f5f5f8;--card:white;--ink:#191923;--mut:#646573;--line:#e4e4ec;background:var(--bg);margin:0;color:var(--ink);font:16px system-ui,sans-serif}body.dark{--bg:#111118;--card:#1d1d27;--ink:#fcfcff;--mut:#b9bac9;--line:#363642;color-scheme:dark}main,header{width:min(1250px,94%);margin:auto}.flex,header,nav,.row,.tools{display:flex;gap:9px;align-items:center;flex-wrap:wrap}header,.row{justify-content:space-between}header{padding:17px 0}aside{background:var(--card);border-bottom:1px solid var(--line)}strong{font-size:20px;letter-spacing:-.8px}strong svg{vertical-align:middle;margin-right:9px}button,select{font:700 14px system-ui;color:inherit;background:var(--card);border:1px solid var(--line);border-radius:10px;padding:9px 13px;cursor:pointer}button:hover,select:hover{border-color:var(--mut);transform:translateY(-1px)}button svg{vertical-align:middle;margin-right:5px}nav{gap:3px;padding:4px;background:var(--bg);border-radius:30px}nav button{border:0;border-radius:30px;padding:8px 16px;background:none;color:var(--mut)}button.active,.primary{color:var(--card);background:var(--ink);border-color:transparent}h1,h2,h3,p{margin:0}h1{font-size:clamp(36px,4vw,56px);letter-spacing:-.055em;line-height:1.07}h2{font-size:22px;letter-spacing:-.7px}h3{font-size:16px}p,small{color:var(--mut);line-height:1.55}.intro{padding:36px 0 26px;gap:24px}.intro p{max-width:610px}.intro .flex{gap:17px}.badge svg{width:78px;display:block}.duo,.grid,.palette{display:grid;gap:19px}.duo{grid-template-columns:1.22fr 1fr}section{background:var(--card);border:1px solid var(--line);padding:22px;border-radius:22px;margin-bottom:20px;min-width:0}.duo section{display:flex;flex-direction:column;gap:16px}.stage{width:100%;aspect-ratio:1.5;border-radius:14px;overflow:hidden;background:#291945;cursor:pointer}.stage svg{display:block;width:100%}.viewer:fullscreen{background:black;display:grid;place-content:center}.viewer:fullscreen .stage{width:min(100vw,150vh)}.viewer:fullscreen .timeline{color:white}.timeline{margin-top:10px;display:flex;align-items:center;gap:10px;font-variant-numeric:tabular-nums;font-size:13px}.timeline button{padding:6px 11px}.timeline input{flex:1;min-width:60px;accent-color:var(--accent)}.logo{flex:1;min-height:205px;display:grid;place-items:center;border-radius:15px;border:1px solid var(--line);background:repeating-conic-gradient(#ececf1 0 25%,#fafafa 0 50%) 0/24px 24px}.logo>svg{width:100%;height:100%;max-height:210px}.logo.wide>svg{width:88%}.tools{margin-top:auto}.tools button{flex:1;white-space:nowrap}.grid{grid-template-columns:repeat(3,minmax(0,1fr));margin-top:21px}.grid img{width:100%;display:block;aspect-ratio:1.5;object-fit:contain;background:var(--bg);border-radius:12px;cursor:zoom-in;border:1px solid var(--line)}article>.row{padding:12px 0}article button{padding:7px 9px;font-size:13px}.palette{grid-template-columns:repeat(auto-fit,minmax(185px,1fr));margin-top:18px}.palette button{padding:0;text-align:left;overflow:hidden}.palette i{display:block;height:100px}.palette span{display:block;padding:13px}.sample{font-size:clamp(24px,4vw,58px);padding:25px 0;letter-spacing:-.04em}.foot{padding:5px 0 40px}dialog{background:var(--card);color:inherit;border:0;padding:16px;border-radius:18px;max-width:95vw}dialog::backdrop{background:#121225aa}dialog img{max-width:86vw;max-height:76vh;display:block;margin:auto auto 12px}output{position:fixed;bottom:25px;left:50%;transform:translateX(-50%);background:var(--ink);color:var(--card);padding:12px 22px;border-radius:30px;z-index:10}output:empty{display:none}label{font-size:14px;color:var(--mut)}.seg button{padding:8px 11px}.seg{gap:5px}
@media(max-width:1020px){.duo{grid-template-columns:1fr}.grid{grid-template-columns:repeat(2,minmax(0,1fr))}.intro p{max-width:100%}}@media(max-width:660px){nav{order:3;width:100%;justify-content:center}nav button{padding:8px 10px}.grid{grid-template-columns:1fr}section{padding:15px}.intro{padding:23px 0}.palette{grid-template-columns:1fr 1fr;gap:10px}.tools button{font-size:13px;padding:9px}.logo{min-height:155px}.logo>svg{max-height:160px}}
.batch{display:flex;gap:10px;align-items:center;flex-wrap:wrap;margin:15px 0}
.badge svg{height:auto}.stage svg{height:100%}.stage{background:var(--bg)}.intro p{font-size:18px}.timeline{flex-wrap:wrap}.timeline input{min-width:76px}.timeline button{color:var(--ink)}.viewer:fullscreen .timeline{padding:0 12px}header nav{order:3;width:100%;flex-wrap:nowrap;overflow:auto;scrollbar-width:thin}nav button{flex:1;white-space:nowrap}.logo>svg{max-width:100%;width:auto;height:auto;max-height:210px}.logo.wide>svg{width:100%}.logo.wide>svg{height:auto}.logo{overflow:hidden}article{min-width:0}.logo>svg.withbg{max-width:100%}.tools{flex-wrap:wrap}.tools button{min-width:90px}.sample{font-weight:700}
@media(max-width:660px){header nav{justify-content:flex-start}.timeline{gap:6px}.timeline button{padding:6px 8px}.palette button{min-width:0}.palette span{font-size:12px;overflow-wrap:anywhere}.intro{gap:12px}.badge svg{width:60px}.seg button{padding:7px}.timeline input{min-width:60px}.tools button{flex-basis:40%}}
</style>
<aside><header><strong><svg width="31" height="31" viewBox="0 0 32 32"><rect width="32" height="32" rx="10" fill="#262339"/><path fill="#c5baff" d="M6 16Q16 16 16 5Q16 16 26 16Q16 16 16 27Q16 16 6 16"/></svg>Brand Studio</strong><nav></nav><button id="theme">☾ Dark</button></header></aside>
<main></main><dialog><img alt="Expanded design"><div class="row"><b></b><button onclick="this.closest('dialog').close()">Close ×</button></div></dialog><output aria-live="polite"></output>
<script>
const brands=BRAND_DATA,cores=[CORE_DATA]
const $=s=>document.querySelector(s),down='<svg width="16" height="16" viewBox="0 0 20 20" stroke="currentColor" stroke-width="1.7" fill="none" stroke-linecap="round" stroke-linejoin="round"><path d="M10 2v10m-4-4 4 4 4-4M3 13v4h14v-4"/></svg>'
let index,b,playing=true,t=0,last=0,urls=[],logoMode=0,ground=0,toastTimer,sets
function toast(msg){$('output').textContent=msg;clearTimeout(toastTimer);toastTimer=setTimeout(()=>$('output').textContent='',3000)}
function save(blob,name){let a=document.createElement('a');a.href=URL.createObjectURL(blob);a.download=name;document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(a.href),60000)}
function htmlFile(){let bytes=Uint8Array.from(atob(b.reel),c=>c.charCodeAt(0));save(new Blob([bytes],{type:'text/html;charset=utf-8'}),b.name+'-Motion.html')}
function fallback(txt){let a=document.createElement('textarea');a.value=txt;document.body.append(a);a.select();let ok=document.execCommand('copy');a.remove();if(ok)toast('Copied');else prompt('Copy text',txt)}
async function copy(txt){try{await navigator.clipboard.writeText(txt);toast('Copied')}catch{fallback(txt)}}
const svgBlob=s=>new Blob([s],{type:'image/svg+xml;charset=utf-8'})
function dims(s){return s.match(/viewBox="0 0 ([\d.]+) ([\d.]+)"/).slice(1).map(Number)}
function png(svg,w,h){return new Promise((resolve,reject)=>{let img=new Image(),url=URL.createObjectURL(svgBlob(svg.replace(/<svg /,'<svg width="'+w+'" height="'+h+'" ')));img.onload=()=>{URL.revokeObjectURL(url);try{let cn=document.createElement('canvas');cn.width=w;cn.height=h;cn.getContext('2d').drawImage(img,0,0,w,h);cn.toBlob(x=>x?resolve(x):reject(),'image/png')}catch(e){reject(e)}};img.onerror=()=>{URL.revokeObjectURL(url);reject()};img.src=url})}
async function output(svg,name,w,h,mode){
try{let job=png(svg,w,h)
if(mode==='copy'){try{await navigator.clipboard.write([new ClipboardItem({'image/png':job})]);toast('PNG copied');return}catch{toast('Clipboard unavailable. Saving PNG instead.')}}
save(await job,name+'-'+w+'x'+h+'.png')}catch{toast('PNG export failed. Try a smaller scale.')}}
function logo(){
let bg=[null,'#ffffff','#10101b',b.main][ground],color=ground===3?b.ink:ground===2?b.onDark:b.onLight
let s=(b.exports||b.logos)[logoMode===3?0:logoMode].replaceAll('CURRENT_INK',color)
if(logoMode===3)s=(b.exports||b.logos)[0].replaceAll('CURRENT_INK',ground>1?'#ffffff':'#111111');if(bg)s=s.replace('>','><rect width="100%" height="100%" fill="'+bg+'"/>')
return s}
function preview(){let stage=$('.logo');stage.classList.toggle('wide',logoMode===1);stage.innerHTML=logo();stage.style.background=ground?[null,"white","#10101b",b.main][ground]:"";document.querySelectorAll('.seg button').forEach((x,i)=>x.classList.toggle('active',i===ground))}
function logoOut(k){let s=logo(),[x,y]=dims(s),w=+$('#size').value,n=b.name+'-'+['Symbol','Signature','Icon','Black'][logoMode]+'-'+['Transparent','Light','Dark','Brand'][ground];s=s.replace('<svg ','<svg width="'+w+'" height="'+Math.round(w*y/x)+'" ');if(k==='svg')save(svgBlob(s),n+'.svg');else if(k==='text')copy(s);else output(logo(),n,w,Math.round(w*y/x),k)}
function show(){let frame=cores[index](t);$('.stage').innerHTML=frame;$('#seek').value=t;$('#timer').textContent=t.toFixed(1)+' / '+b.duration+'s'}
let track=null
function soundToggle(){if(track){track.pause();track=null;$('#sound').textContent='Sound off';return}
track=new Audio(b.audio);track.loop=true;track.currentTime=t;$('#sound').textContent='Sound on';play(true)}
function play(v){if(track){if(v){track.currentTime=t;track.play().catch(()=>toast('Audio unavailable'))}else track.pause()}playing=v;$('#pause').textContent=v?'Pause':'Play';last=performance.now()}
function loop(now){if(playing&&!document.hidden){t=track?track.currentTime:(t+Math.max(0,Math.min(100,now-last))/1000)%b.duration;show()}last=now;requestAnimationFrame(loop)}
function setTime(v){play(false);t=+v;show()}
const crcTable=Array.from({length:256},(_,x)=>{for(let j=0;j<8;j++)x=x&1?(x>>>1)^0xedb88320:x>>>1;return x>>>0})
function block(...a){const bytes=new Uint8Array(a.reduce((s,v)=>s+v[0],0)),dv=new DataView(bytes.buffer);let n=0;for(let [size,v] of a){dv['setUint'+size*8](n,v,true);n+=size}return bytes}
async function zipImages(entries){
let data=[],dir=[],off=0,length=0
for(const [name,blob] of entries){
const bytes=new Uint8Array(await blob.arrayBuffer()),filename=new TextEncoder().encode(name)
let crc=-1;for(let x of bytes)crc=(crc>>>8)^crcTable[(crc^x)&255];crc=(crc^-1)>>>0
const body=[[2,20],[2,2048],[2,0],[2,0],[2,33],[4,crc],[4,bytes.length],[4,bytes.length],[2,filename.length],[2,0]]
const local=block([4,0x04034b50],...body),central=block([4,0x02014b50],[2,20],...body,[2,0],[2,0],[2,0],[4,0],[4,off])
data.push(local,filename,blob);dir.push(central,filename);length+=central.length+filename.length;off+=local.length+filename.length+blob.size
}
return new Blob([...data,...dir,block([4,0x06054b50],[2,0],[2,0],[2,entries.length],[2,entries.length],[4,length],[4,off],[2,0])],{type:'application/zip'})
}
let busy=false
async function batch(all,zip){
if(busy)return toast('Finishing the current export')
busy=true
let was=playing,current=index,items=[],files=[],slug=all?'All-Brands':b.name,scale=all?1:Number($('#slides').value)
play(false)
for(const obj of all?brands:[b])obj.slides.forEach((s,j)=>items.push([obj.name,String(j+1).padStart(2,'0')+'-'+obj.slideNames[j].replace(/[^a-z0-9]+/gi,'-'),s,obj.css]))
let columns=Math.min(items.length,all?Math.ceil(Math.sqrt(items.length)):2),rows=Math.ceil(items.length/columns),gap=all?10:24,w=all?750:dims(items[0][2])[0],h=all?500:dims(items[0][2])[1],canvas=document.createElement('canvas')
try{
if(!zip){canvas.width=columns*(w+gap)+gap;canvas.height=rows*(h+gap)+gap;let ctx=canvas.getContext('2d');ctx.fillStyle='#eaeaf0';ctx.fillRect(0,0,canvas.width,canvas.height)}
let k=0
for(const [name,title,s,css] of items){
toast('Preparing slide '+(k+1)+' of '+items.length)
let [sw,sh]=dims(s),fit=zip?scale:Math.min(w/sw,h/sh);let img=await png(s.replace('>','><style>'+css+'</style>'),Math.round(sw*fit),Math.round(sh*fit))
if(zip)files.push([name+'/'+title+'.png',img])
else{let bitmap=await createImageBitmap(img);canvas.getContext('2d').drawImage(bitmap,gap+k%columns*(w+gap)+(w-bitmap.width)/2,gap+Math.floor(k/columns)*(h+gap)+(h-bitmap.height)/2);bitmap.close()}
k++
}
if(zip)save(await zipImages(files),slug+'-Slides-'+scale+'x.zip')
else save(await new Promise((ok,err)=>canvas.toBlob(x=>x?ok(x):err(),'image/png')),slug+'-Board.png')
toast('Export ready')
}catch(ex){console.error(ex);toast('Export failed. Open the saved HTML in a desktop browser or lower the scale.')}
finally{canvas.width=1;canvas.height=1;busy=false;if(index===current&&was)play(true)}
}
function batchControls(){
return `<div class="batch"><button onclick="batch(false,false)">Download PNG board</button><button class="primary" onclick="batch(false,true)">Separate PNGs · ZIP</button><small>Board at 1× · ZIP at selected scale</small>${brands.length>1?'<button onclick="batch(true,false)">Collection board</button><button onclick="batch(true,true)">All brands ZIP · 1×</button>':''}</div>`
}
function renderSet(key,title,list){
sets[key]=list
return '<section><div class="row"><div><h2>'+title+'</h2><small>'+list.length+' designs · Select a preview to enlarge</small></div><label>PNG scale &nbsp;<select id="'+key+'" onchange="sizes(\''+key+'\')">'+[1,2,3,4].map(v=>'<option value="'+v+'">'+v+'×</option>').join('')+'</select></label></div>'+(key==="slides"?batchControls():"")+'<div class="grid">'+list.map(([name,s,w,h],i)=>{
let url=URL.createObjectURL(svgBlob(s));urls.push(url)
return `<article><img src="${url}" loading="lazy" tabindex="0" alt="${name}" onclick="zoom(this)" onkeydown="if(event.key==='Enter')zoom(this)"><div class="row"><div><h3>${name}</h3><small id="${key+i}">${w} × ${h}</small></div><div class="flex"><button onclick="asset('${key}',${i},'copy')">Copy PNG</button>${key==='slides'?'<button onclick="save(svgBlob(sets.slides['+i+'][1]),b.name+&quot;-Slide-'+(i+1)+'.svg&quot;)">SVG</button><button onclick="copy(sets.slides['+i+'][1])">Copy SVG</button>':''}<button onclick="asset('${key}',${i})">${down}PNG</button></div></div></article>`}).join('')+'</div></section>'}
function sizes(key){let scale=+$('#'+key).value;sets[key].forEach(([n,s,w,h],i)=>$('#'+key+i).textContent=w*scale+' × '+h*scale)}
function stillPNG(){play(false);let k=+$('#motion').value;output(cores[index](t).replace('>','><style>'+b.css+'</style>'),b.name+'-Frame-'+t.toFixed(2),1620*k,1080*k)}
function asset(key,i,mode){let [n,s,w,h]=sets[key][i],k=+$('#'+key).value;output(s,b.name+'-'+key+'-'+(i+1)+'-'+n.replaceAll(' ','-'),w*k,h*k,mode)}
function zoom(img){$('dialog img').src=img.src;$('dialog b').textContent=img.alt;$('dialog').showModal()}
function vars(){copy(':root {\n'+b.colors.map(([a,c])=>'  --'+b.name.toLowerCase().replace(/[^a-z0-9-]+/g,'-')+'-'+a.toLowerCase().replace(/[^a-z0-9-]+/g,'-')+': #'+c+';').join('\n')+'\n}')}
function select(i){if(track){track.pause();track=null}
index=i;b=brands[i];sets={};t=0;logoMode=ground=0
urls.forEach(u=>URL.revokeObjectURL(u));urls=[]
$('nav').innerHTML=brands.map((v,j)=>`<button onclick="select(${j})" class="${i===j?'active':''}">${v.name}</button>`).join('')
$('#font').textContent=b.css
document.body.style.setProperty('--accent',b.main)
const still=b.times.map((v,j)=>[b.labels[j],cores[i](v).replace('>','><style>'+b.css+'</style>'),1620,1080])
const slides=b.slides.map((s,j)=>[b.slideNames[j],s.replace('>','><style>'+b.css+'</style>'),...dims(s)])
$('main').innerHTML=`<div class="row intro"><div class="flex"><div class="badge">${b.logos[2]}</div><div><h1>${b.name}</h1><small>${b.tag} · Brand identity</small></div></div><p>${b.summary}</p></div>
<div class="duo"><section><div class="row"><div><h2>Motion reel</h2><small>${b.duration}s loop · 1620 × 1080 · 60 fps timeline</small></div><button class="primary" onclick="htmlFile()">${down}Download HTML</button></div>
<div class="viewer"><div class="stage" role="button" aria-label="Play or pause reel" tabindex="0" onkeydown="if(event.key===&quot;Enter&quot;||event.code===&quot;Space&quot;){event.preventDefault();play(!playing)}" onclick="play(!playing)"></div><div class="timeline"><button id="pause" onclick="play(!playing)">Pause</button><input id="seek" aria-label="Reel position" type="range" min="0" max="${b.duration-.001}" step=".001" oninput="setTime(this.value)"><span id="timer"></span>${b.audio?'<button id="sound" onclick="soundToggle()">Sound off</button>':''}<button title="Replay" aria-label="Replay" onclick="t=0;show();play(true)">↻</button><button aria-label="Fullscreen" title="Fullscreen" onclick="full()">⛶</button></div></div><div><button onclick="stillPNG()">Save current frame · PNG</button></div></section>
<section><div class="row"><h2>Logo assets</h2><select aria-label="Logo type" onchange="logoMode=this.selectedIndex;preview()"><option>Symbol</option><option>Signature</option><option>App icon</option><option>Black mark</option></select></div>
<div class="flex seg">${['Transparent','Light','Dark','Brand'].map((s,j)=>`<button onclick="ground=${j};preview()">${s}</button>`).join('')}</div>
<div class="logo"></div><div class="row"><small>Centered with padding · Background included</small><label>Width <select id="size">${[256,512,1024,2048,4096].map(n=>'<option '+(n===1024?'selected':'')+' value="'+n+'">'+n+' px</option>').join('')}</select></label></div><div class="tools"><button onclick="logoOut('text')">Copy SVG</button><button onclick="logoOut('svg')">${down}SVG</button><button onclick="logoOut('copy')">Copy PNG</button><button class="primary" onclick="logoOut('png')">${down}PNG</button></div></section></div>
${renderSet('motion','Motion stills',still)}${renderSet('slides','Brand slides',slides)}
<section><div class="row"><h2>Color palette</h2><div class="flex"><button onclick="copy(b.colors.map(c=>'#'+c[1]).join(', '))">Copy all HEX</button><button onclick="vars()">Copy CSS variables</button></div></div>
<div class="palette">${b.colors.map(([n,h])=>`<button onclick="copy('#${h}')"><i style="background:#${h}"></i><span>${n} · #${h}<br><small>RGB ${h.match(/../g).map(q=>parseInt(q,16)).join(', ')}</small></span></button>`).join('')}</div></section>
<section><div class="row"><h2>Typography · ${b.font}</h2><div class="flex"><button onclick="copy(b.font)">Copy font name</button><button onclick="copy('font-family: '+JSON.stringify(b.font)+', sans-serif;')">Copy CSS</button><button ${b.fontUrl?"":"hidden"} onclick="fontLink()">Copy font link</button></div></div><div class="sample" style="font-family:&quot;${b.font}&quot;"><b>${b.headline}</b><br>Aa Bb Cc 0123456789</div><small>${b.weights}</small></section>
<p class="foot">Brand Studio &nbsp; / &nbsp; ${b.name} &nbsp; · &nbsp; Downloaded reels play offline. Press Space to pause or resume.</p>`
preview();show();play(!matchMedia('(prefers-reduced-motion: reduce)').matches);$('nav .active').scrollIntoView({block:'nearest',inline:'nearest'})
}
function fontLink(){copy('<link rel="stylesheet" href="'+b.fontUrl+'">')}
async function full(){try{if(document.fullscreenElement)await document.exitFullscreen();else await $('.viewer').requestFullscreen()}catch{toast('Fullscreen unavailable. Open the downloaded HTML.')} }
$('#theme').onclick=()=>{$('#theme').textContent=document.body.classList.toggle('dark')?'☀ Light':'☾ Dark'}
document.addEventListener('keydown',ev=>{if(ev.key==='r'&&ev.target===document.body){t=0;show();play(true)}if(ev.code==='Space'&&ev.target===document.body){ev.preventDefault();play(!playing)}})
let style=document.createElement('style');style.id='font';document.head.append(style);select(0);requestAnimationFrame(loop)
</script><template id="licenses">FONT_NOTICES</template></html>
````

## assets/reel.html

````
<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>REEL_TITLE</title><style>REEL_CSS
body{margin:0;background:#12121b;display:grid;place-items:center;height:100dvh}main{width:min(100vw,150dvh);aspect-ratio:3/2;cursor:pointer}svg{display:block;width:100%}</style>
<main tabindex="0" aria-label="Animated brand showcase. Click or press Space to pause. Press R to replay."></main>
<script>
const frame=REEL_ENGINE,duration=REEL_LENGTH,stage=document.querySelector('main')
let time=0,prev=performance.now(),paused=window.matchMedia?.('(prefers-reduced-motion: reduce)')?.matches??false,exporting=false
function paint(t){stage.innerHTML=frame(t)}
function tick(now){if(!exporting&&!paused&&!document.hidden){time=(time+Math.min(.1,Math.max(0,(now-prev)/1000)))%duration;paint(time)}prev=now;requestAnimationFrame(tick)}
function toggle(){paused=exporting?false:!paused;exporting=false;prev=performance.now()}
stage.onclick=toggle
onkeydown=e=>{if(e.code==='Space'){e.preventDefault();toggle()}if(e.code==='KeyR'){time=0;paused=exporting=false;prev=performance.now();paint(0)}}
window.d3Motion={duration,fps:60,width:1620,height:1080,renderAt(t,canvas){exporting=true;time=t%duration;if(time<0)time+=duration;paint(time);return false}}
paint(0);requestAnimationFrame(tick)
</script></html>
````

## scripts/build.py

````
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
````

## scripts/check-motion.mjs

````
// Run only on trusted code you reviewed. Node 18+
import fs from 'node:fs'
import path from 'node:path'
const [, , dir, output]=process.argv
if(!output)throw Error('Use node check-motion.mjs PROJECT NEW_PROOF_DIRECTORY')
const read=n=>fs.readFileSync(path.join(dir,n),'utf8')
const {duration:d,stills,joins=[]}=JSON.parse(read('brand.json'))
const frame=Function(read('motion.js')+'\nreturn frame')()
fs.mkdirSync(output)
const sample=new Set([0,1,Math.round(d*60)-1,...Object.values(stills).map(t=>Math.round(t*60))])
for(const t of [0,...joins,d])for(const delta of [-6,-5,-4,-3,-2,-1,0,1,2,3,4,5,6])sample.add(Math.round(t*60)+delta)
const render=t=>{
 const s=frame(t)
 if(!/^<svg\b/.test(s)||!s.includes('viewBox="0 0 1500 1000"')||!/\<\/svg\>\s*$/.test(s)||/NaN|Infinity|undefined|<script|foreignObject/.test(s))throw Error('Invalid SVG at '+t)
 return s
}
for(let i=0;i<d*60;i++){
 const s=render(i/60)
 if(sample.has(i)||i%30===0){
  fs.writeFileSync(path.join(output,String(i).padStart(5,'0')+'.svg'),s)
  if(s!==render(i/60))throw Error('Repeated frame differs at '+i)
 }
}
console.log('All timeline samples evaluated. Compare the last real frames with frame zero and inspect contact sheets. Endpoint string equality alone is insufficient.')
````

## scripts/check-studio.mjs

````
// Node 18+. Run only on trusted locally authored output. No browser is simulated visually.
import fs from 'node:fs'
import path from 'node:path'
import assert from 'node:assert/strict'
import {fileURLToPath} from 'node:url'
import crypto from 'node:crypto'
const dir=process.argv[2]
if(!dir) throw Error('Usage: node scripts/check-studio.mjs OUTPUT_FOLDER')
const read=p=>fs.readFileSync(p,'utf8').replaceAll('\r\n','\n')
const template=read(fileURLToPath(new URL('../assets/studio.html',import.meta.url)))
assert.equal(crypto.createHash('sha256').update(template).digest('hex'),'e68f8f3064f76ef95efb5b37ac2e56c044a33921ee440633f33981a1ad7375f6')
const page=read(path.join(dir,'Brand-Studio.html'))
let pos=0
for(const piece of template.split(/BRAND_DATA|CORE_DATA|FONT_NOTICES/)){
 let n=page.indexOf(piece,pos);assert(n>=0,'Interface differs from approved shell');pos=n+piece.length
}
const code=page.split('<script>')[1].split('</script>')[0]
const nodes={},stub=()=>({textContent:'',style:{setProperty(){}},classList:{toggle(){}},scrollIntoView(){},value:1})
const doc={body:stub(),querySelector:q=>nodes[q]??=stub(),querySelectorAll:()=>[],createElement:stub,addEventListener(){},head:{append(){}}}
const test=Function('document','matchMedia','requestAnimationFrame','assert','verify',code+`
assert(brands.length>0)
for(let j=0;j<brands.length;j++){
 select(j)
 for(let key of ['Motion reel','Logo assets','Save current frame','Motion stills','Brand slides','Download PNG board','Separate PNGs','Color palette','Typography'])assert($('main').innerHTML.includes(key),key)
 for(let mode=0;mode<4;mode++)for(let bg=0;bg<4;bg++){
  logoMode=mode;ground=bg;preview()
  assert(!logo().includes('CURRENT_INK'))
  assert(dims(logo()).every(v=>v>0))
 }
 assert(sets.slides.length===b.slideNames.length && sets.motion.length===b.times.length)
 const valid=s=>assert(s.includes('<svg')&&!/NaN|undefined|Infinity/.test(s))
 for(let a of [...sets.slides,...sets.motion])valid(a[1])
 let first=$('.stage').innerHTML
 setTime(.81*b.duration);valid($('.stage').innerHTML)
 setTime(.17*b.duration);valid($('.stage').innerHTML)
 setTime(0);assert.equal(first,$('.stage').innerHTML)
 play(true);loop(last+50);assert(t>0)
 verify(b)
}
`)
const files=fs.readdirSync(dir,{withFileTypes:true}).filter(d=>d.isDirectory()).flatMap(d=>{
 const sub=path.join(dir,d.name)
 return fs.readdirSync(sub).filter(n=>n.endsWith('-Motion.html')).map(n=>path.join(sub,n))
})
test(doc,()=>({matches:false}),()=>{},assert,b=>{
 const raw=Buffer.from(b.reel,'base64')
 const i=files.findIndex(f=>fs.readFileSync(f).equals(raw))
 assert(i>=0,'Embedded reel mismatch for '+b.name)
 files.splice(i,1)
 console.log(b.name+' passed')
})
assert.equal(files.length,0)
console.log('Shell, selection logic, SVG output, seeking and reel bytes checked. Browser and download tests still required.')
````

## scripts/export-boards.py

````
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
````
