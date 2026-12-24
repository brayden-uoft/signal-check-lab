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
 json(base+'tokenizer.json'),json(base+'tokenizer_config.json'),json('graph.json'),json('probe.json')])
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
 const patched=new Uint8Array(raw.length+g.tail.length+g.prefix.length-g.start)
 patched.set(g.prefix);patched.set(raw.subarray(g.start,g.end),g.prefix.length)
 const end=g.prefix.length+g.end-g.start
 patched.set(g.tail,end);patched.set(raw.subarray(g.end),end+g.tail.length)
 session=await ort.InferenceSession.create(patched,{executionProviders:['wasm']})
}
function tensor(a){return new ort.Tensor('int64',BigInt64Array.from(a,BigInt),[1,a.length])}
async function run({q,history,force,guard}){
 if(!session)await init()
 const turn=(role,text)=>'<|im_start|>'+role+'\n'+text.replaceAll('<|','< |')+'<|im_end|>\n'
 const prompt=turn('system',graph.system)+history.slice(-4).map(([role,text])=>turn(role,text.slice(0,450))).join('')+turn('user',q)+'<|im_start|>assistant\n'
 let ids=tokenizer.encode(prompt).ids
 let kv=Array.from({length:60},()=>new ort.Tensor('float32',new Float32Array(0),[1,3,0,64]))
 const output=[]
 let past=0
 postMessage({status:'Reading your question…'})
 for(let i=0;i<128;i++){
 const args=[tensor(ids),tensor(Array(past+ids.length).fill(1)),tensor(ids.map((_,j)=>past+j)),...kv]
 const results=await session.run(Object.fromEntries(session.inputNames.map((key,j)=>[key,args[j]])))
 const [logits,...rest]=session.outputNames.map(k=>results[k])
 const h=rest.pop()
 if(!i){
 const state=h.data.subarray(h.data.length-576)
 const z=state.reduce((sum,x,j)=>sum+x*probe.w[j],probe.b)
 const score=1/(1+Math.exp(-z))
 postMessage({score})
 if(!force&&guard&&score<probe.threshold){postMessage({done:true,abstain:true});return}
 }
 kv=rest
 past+=ids.length
 const l=logits.data.subarray(logits.data.length-49152)
 let best=0
 for(let j=1;j<l.length;j++)if(l[j]>l[best])best=j
 if(best===2||best===1)break
 ids=[best];output.push(best)
 postMessage({text:tokenizer.decode(output)})
 }
 postMessage({done:true,truncated:output.length===128})
}
onmessage=e=>run(e.data).catch(err=>postMessage({error:String(err)}))
