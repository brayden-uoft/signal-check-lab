const vocab=new Map(router.v.map((g,i)=>[g,i]))
function infer(q){
 const s=' '+q.toLowerCase().replace(/[’']/g,'').replace(/\d+\.?\d*/g,'0').replace(/[^a-z0-9]+/g,' ').trim()+' '
 const grams=new Set()
 for(let n=2;n<=5;n++)for(let i=0;i<=s.length-n;i++)grams.add(s.slice(i,i+n))
 const ids=[...grams].map(g=>vocab.get(g)).filter(i=>i!==undefined)
 const h=router.b.slice()
 for(const i of ids)router.W[i].forEach((w,j)=>h[j]+=w/Math.sqrt(ids.length))
 const z=router.U.map((row,i)=>row.reduce((a,w,j)=>a+w*Math.max(0,h[j]),router.c[i]))
 function top(scores,names){
 const m=Math.max(...scores)
 return [names[scores.indexOf(m)],1/scores.reduce((a,x)=>a+Math.exp(x-m),0)]
 }
 const [k,p]=top(z.slice(0,-4),router.topics),[a,r]=top(z.slice(-4),router.actions)
 return {k,p,a,r,match:ids.length/grams.size}
}
