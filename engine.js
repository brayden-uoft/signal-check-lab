const base='https://huggingface.co/HuggingFaceTB/SmolLM2-135M-Instruct/resolve/12fd25f77366fa6b3b4b768ec3050bf629380bac/'
const cdn='https://cdn.jsdelivr.net/npm/onnxruntime-web@1.23.2/dist/'
let ort,session,tokenizer,graph,probe
async function get(url){
 const r=await fetch(url)
 if(!r.ok)throw Error(url+' '+r.status)
 return r
}
const json=async url=>(await get(url)).json()
async function init(){
 postMessage({status:'Loading inference engine…'})
 const [runtime,{Tokenizer},vocab,config,g,head]=await Promise.all([
 import(cdn+'ort.wasm.min.mjs'),import('https://cdn.jsdelivr.net/npm/@huggingface/tokenizers@0.3.0/dist/tokenizers.mjs'),
 json(base+'tokenizer.json'),json(base+'tokenizer_config.json'),json('adapter.json'),json('policy.json')])
 graph=g;probe=head;ort=runtime
 tokenizer=new Tokenizer(vocab,config)
 ort.env.wasm.numThreads=1
 ort.env.wasm.wasmPaths=cdn
 const url=base+'onnx/model_q4.onnx'
 const cache=await caches.open('smol-12fd25f')
 const cached=await cache.match(url)
 postMessage({status:cached?'Reading cached model…':'Downloading SmolLM2 · 182 MB…'})
 const response=cached||await get(url)
 const raw=new Uint8Array(await response.arrayBuffer())
 const hash=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',raw)),n=>n.toString(16).padStart(2,'0')).join('')
 if(hash!=='933577110303a2964096d19b6f15d3b4639bef7f99481ac0b61d9f3ad72f392a'){
 await cache.delete(url);throw Error('Model checksum mismatch')
 }
 if(!cached)await cache.put(url,new Response(raw)).catch(()=>{})
 postMessage({status:'Starting the language model…'})

 const bytes=s=>Uint8Array.from(atob(s),c=>c.charCodeAt(0))
 const patched=new Uint8Array(await new Blob([bytes(g.prefix),raw.subarray(g.start,g.offset),bytes(g.insert),raw.subarray(g.offset+g.skip,g.end),bytes(g.tail),raw.subarray(g.end)]).arrayBuffer())
 session=await ort.InferenceSession.create(patched,{executionProviders:['wasm']})
}
function tensor(a){return new ort.Tensor('int64',BigInt64Array.from(a,BigInt),[1,a.length])}
function empty(){return Array.from({length:60},()=>new ort.Tensor('float32',new Float32Array(0),[1,3,0,64]))}
async function step(ids,kv,past,review){
 const args=[tensor(ids),tensor(Array(past+ids.length).fill(1)),tensor(ids.map((_,j)=>past+j)),...kv,new ort.Tensor('float32',Float32Array.of(+review),[1])]
 const result=await session.run(Object.fromEntries(session.inputNames.map((key,j)=>[key,args[j]])))
 const [logits,...cache]=session.outputNames.map(k=>result[k])
 return [logits.data.subarray(logits.data.length-49152),cache]
}
function encode(q,history=[],general=false){
 const turn=(role,text)=>'<|im_start|>'+role+'\n'+text.replaceAll('<|','< |')+'<|im_end|>\n'
 const system=general?'Answer concisely. Ask for missing details. State uncertainty when you lack evidence.':graph.system
 return tokenizer.encode(turn('system',system)+history.slice(-4).map(([role,text])=>turn(role,text.slice(0,450))).join('')+turn('user',q)+'<|im_start|>assistant\n').ids
}
async function judge(q,text,lp){
 const query='Question: '+q+'\nDraft: '+text+'\nDoes the draft correctly answer the question? Reply Yes or No.'
 const [l]=await step([...encode(query),...tokenizer.encode('Decision:').ids],empty(),0,true)
 const z=(l[9230]-l[2838])/graph.temp
 const x=lp.length?lp:[-10],avg=a=>a.reduce((s,v)=>s+v,0)/a.length,m=avg(x)
 const vec=[z,m,Math.sqrt(avg(x.map(v=>(v-m)**2))),Math.min(...x),avg(x.slice(0,5)),x.length>5?avg(x.slice(5)):m,x.filter(v=>v<-.5).length/x.length]
 return {score:1/(1+Math.exp(-vec.reduce((s,v,i)=>s+v*probe.w[i],probe.b))),review:1/(1+Math.exp(-z))}
}
async function run({q,history,force,guard,general,excerpt}){
 if(!session)await init()
 if(excerpt){
  const query='Question: '+q+'\nDraft: '+excerpt+'\nDoes the draft correctly answer the question? Reply Yes or No.'
  const tokens=[...encode(query,[],true),...tokenizer.encode('Decision:').ids]
  if(tokens.length>650){
   const shorter='Draft: '+excerpt+'\nIs this accurate? Reply Yes or No.'
   tokens.splice(0,tokens.length,...encode(shorter,[],true),...tokenizer.encode('Decision:').ids)
   if(tokens.length>650)throw Error('Segment exceeds model limits')
  }
  const [l]=await step(tokens,empty(),0,true)
  const score=1/(1+Math.exp((l[2838]-l[9230])/graph.temp))
  postMessage({score,done:true});return
 }
 let ids=encode(q,history,general),kv=empty(),past=0,decided=force
 const out=[],lp=[]
 postMessage({status:'Writing a draft…'})
 for(let i=0;i<128;i++){
 const [l,next]=await step(ids,kv,past,false)
 kv=next;past+=ids.length
 let best=0
 for(let j=1;j<l.length;j++)if(l[j]>l[best])best=j
 const end=best===2||best===1
 if(!end){
 ids=[best];out.push(best)
 if(!decided){
 let sum=0
 for(let j=0;j<l.length;j++)sum+=Math.exp(l[j]-l[best])
 lp.push(-Math.log(sum))
 }
 }
 const text=tokenizer.decode(out)
 if(!decided&&(end||out.length>=16)){
 postMessage({status:'Checking the draft…'})
 const verdict=await judge(q,text,lp)
 postMessage(verdict);decided=true
 if(guard&&verdict.score<.5){postMessage({done:true,abstain:true});return}
 }
 if(decided)postMessage({text})
 if(end)break
 }
 postMessage({done:true,truncated:out.length===128})
}
onmessage=e=>run(e.data).catch(err=>postMessage({error:String(err)}))
