/* Local evidence only. Never follow arbitrary URLs from an imported chat. */
function evidenceFor(part,inventory,reply=''){
 const checks=[]
 // Scope build behavior to the demo being discussed, never arbitrary sites.
 if(inventory?.browserDownload==='first-inference' &&
    /signal check|brayden-uoft\.github\.io\/signal-check-lab/i.test(reply) &&
    /\b(first (?:visit|page load)|opening the page)\b.{0,60}\b(download|load|fetch)\w*/i.test(part.text) &&
    /\b(model|smollm2)\b/i.test(part.text) &&
    !/\b(no|never|not|doesn.t|incorrect|wrong|false|mistake|other site)\b|[“”"]|\?/i.test(part.text))
  checks.push({type:'conflict',note:'Check download timing · Signal Check loads the browser model on first inference, not on page open.'})
 for(const note of (typeof Transcript==='undefined'?require('./transcript.js'):Transcript).signals(part.text)){
  if(!note.startsWith('Check arithmetic'))continue
  const quoted=part.kind==='quotation'||/["“‘`][^"”’`]*\d+\s*[+*/÷×−-][^"”’`]*=["“‘`]?[^"”’`]*["”’`]/.test(part.text)
  const corrected=/\b(wrong|mistake|invalid|false|incorrect|error|bad example|not true|should not)\b/i.test(part.text)
  checks.push({type:quoted||corrected?'reported':'conflict',note:(quoted||corrected?'Reported equation · ':'')+note})
 }
 for(const m of part.text.matchAll(/(!?)\[[^\]]*\]\((https?:\/\/[^\s)]+)\)/g)){
  try{
   const url=new URL(m[2])
   const base=new URL(inventory?.root||'https://invalid.example/')
   const path=decodeURIComponent(url.pathname.slice(base.pathname.length))
   if(inventory&&url.origin===base.origin&&url.pathname.startsWith(base.pathname)&&path&&!path.includes('/')){
    const exists=inventory.files.includes(path)
    checks.push({type:exists?'match':'conflict',note:(exists?'Listed in site build · ':'Missing from site build · ')+path})
   }else if(m[1])checks.push({type:'unverified',note:'Image link needs inspection · '+url.hostname})
  }catch{checks.push({type:'unverified',note:'Invalid link syntax'})}
 }
 return checks
}
function applyReference(parts,source){
 if(!source.trim())return
 const keys=s=>new Set(s.toLowerCase().match(/[\p{L}\p{N}]{3,}/gu)?.filter(w=>!['that','this','the','and','for','with','are','was','from','can','you','has','its','into','will','have'].includes(w))||[])
 const refs=source.split(/\n+|(?<=[.!?])\s+/).filter(Boolean).map(text=>({text,words:keys(text)}))
 for(const p of parts){
  const terms=keys(p.text)
  let best=1
  for(const {text,words} of refs){
   let n=0
   for(const w of terms)if(words.has(w))n++
   if(n>best){p.reference=text.slice(0,156);best=n}
  }
  if(p.reference)p.context=('Source: '+p.reference+'\n'+p.context).slice(0,350)
 }
}
if(typeof module!=='undefined')module.exports={evidenceFor,applyReference}

