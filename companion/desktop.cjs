const {inspect,correction}=require('./context.js')
const {claims}=require('./transcript.js')
const fs=require('node:fs')
async function main(){
 const {history,reply,model}=JSON.parse(fs.readFileSync(0,'utf8'))
 const issues=inspect(history,reply)
 let status='Local text checks'
 if(model&&!issues.length){
  try{
   const q=history.filter(m=>m.role==='user').at(-1)?.content||''
   const parts=claims(q,reply,history.at(-1)?.content||'')
   let n=0
   for(const [i,p] of parts.entries()){
    if(p.kind!=='claim')continue
    const req=await fetch('http://127.0.0.1:8770/review',{method:'POST',headers:{Origin:'http://127.0.0.1:8770','Content-Type':'application/json'},body:JSON.stringify({q:p.context,text:p.text}),signal:AbortSignal.timeout(30000)})
    if(!req.ok)throw Error('offline')
    const {score}=await req.json();n++
    if(score<.3)issues.push({type:'model',position:i+1,note:'Inkling · '+Math.round(score*100)+'% · '+p.text.slice(0,100)})
   }
   status='Inkling · '+n+' claims'
  }catch{status='Inkling offline · text checks only'}
 }
 process.stdout.write(JSON.stringify({status,alert:issues.map(x=>x.note).join('\n'),prompt:issues.length?correction(issues):''}))
}
main().catch(()=>process.exitCode=1)
