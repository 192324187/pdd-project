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
