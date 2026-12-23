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
