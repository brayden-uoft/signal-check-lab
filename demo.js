const el=id=>document.getElementById(id)
const pct=n=>(100*n).toFixed(1)+'%'
let worker=null,busy=false,historyTurns=[],active=null
const log=el('chat')
function scrollChat(){log.scrollTop=log.scrollHeight}
function line(text,cls='msg'){
 const d=document.createElement('div')
 d.className=cls;d.textContent=text;log.append(d);scrollChat();return d
}
function setBusy(v){
 busy=v;el('send').hidden=v;el('engine').disabled=v;el('stop').hidden=!v
 for(const b of document.querySelectorAll('#examples button, #send, .msg button'))b.disabled=v
}
function stop(){
 if(controller)controller.abort();if(worker)worker.terminate()
 worker=null
 if(active)active.note.textContent='Generation stopped'
 active=null;setBusy(false)
}
function clearChat(){
 if(busy)stop();historyTurns=[];log.replaceChildren()
 el('input').value=''
 el('intro').hidden=false;el('new').hidden=true
}
function remember(q,text){historyTurns.push(['user',q],['assistant',text]);historyTurns=historyTurns.slice(-4)}
function draft(q,history,force=false){
 if(busy)return
 setBusy(true)
 const note=line(force?'Unverified draft':'Preparing model…','note')
 const bubble=line('')
 active={note,bubble}
 function fail(reason){
  note.textContent='Model unavailable';bubble.textContent=reason+' Try a desktop browser with WebAssembly and check access to Hugging Face and jsDelivr.'
  active=null;stop()
 }
 if(!worker)worker=new Worker('engine.js',{type:'module'})
 worker.onerror=e=>fail(e.message||'Could not start inference.')
 worker.onmessage=({data:m})=>{
  if(m.error){fail(m.error);return}
  if(m.status)note.textContent=force?'Unverified draft':m.status
  if(m.score!==undefined){


   note.textContent=(m.score<.5?'Uncertain':'Reviewed')+' · '+pct(m.score)+' estimated short-answer success'+(force?' · unverified draft':'')
  }
  if(m.text!==undefined)bubble.textContent=m.text
  if(m.done){
   if(m.abstain){
    note.classList.add('warn')
    bubble.textContent='I’m unsure about this answer. Check a reference before relying on it.'
    const btn=document.createElement('button')
    btn.textContent='Generate unverified draft'
    btn.onclick=()=>{btn.remove();draft(q,history,true)}
    bubble.append(btn)
   }else{
    if(m.truncated)note.textContent+=' · 128-token limit'
    remember(q,bubble.textContent)
   }
   active=null;setBusy(false)
  }
  scrollChat()
 }
 worker.postMessage({q,history,force,general:true,guard:el('guard').checked})
}
const localApp=location.hostname==='127.0.0.1'&&location.port==='8770'
function needsLocal(view,retry){
 if(localApp||el('engine').value!=='inkling')return false
 el('localLink').href='http://127.0.0.1:8770/#'+view
 el('useBrowser').onclick=()=>{
  el('connect').close()
  el('engine').value='smol'
  el('engine').onchange()
  retry()
 }
 el('connect').showModal()
 return true
}
function send(q){
 if(busy||!q)return
 if(needsLocal('ask',()=>send(q)))return false
 el('intro').hidden=true;el('new').hidden=false;line(q,'msg user')
 if(el('engine').value==='inkling')return inkling(q)
 draft(q,historyTurns.slice())
}

let controller=null
async function inkling(q){
 const req=new AbortController();controller=req;setBusy(true)
 const note=line('Inkling · drafting locally…','note')
 active={note}
 try{
 const res=await fetch('/inkling',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({history:historyTurns,q}),signal:req.signal})
 if(!res.ok)throw Error('Start the local Inkling server on port 8670.')
 const data=await res.json()
 if(!data.text)throw Error('No text returned. Try a shorter request.')
 if(typeof data.score!=='number'){
  note.textContent='Inkling · review failed. Retry before relying on this draft.'
  note.classList.add('warn')
 }else{
  note.textContent='Inkling · '+pct(data.score)+' confidence · first claim'
  const explain=document.createElement('details')
  const title=document.createElement('summary')
  title.textContent='What was scored?'
  explain.append(title)
  const desc=document.createElement('p')
  desc.textContent='“'+data.excerpt+'” — '+(data.adapted?'Adapted':'Base')+' Inkling’s True vs False preference. Experimental estimate, not calibrated on free-form answers.'
  explain.append(desc);log.append(explain)
 }
 const show=()=>{line(data.text);remember(q,data.text)}
 if(el('guard').checked&&data.score<.5){
  note.classList.add('warn')
  const msg=line('I’m unsure of my first claim. Check an independent source.')
  const btn=document.createElement('button')
  btn.textContent='Show unverified draft';btn.onclick=()=>{btn.remove();show()}
  msg.append(btn)
 }else show()
 }catch(e){if(!req.signal.aborted)note.textContent=e.message}
 finally{if(controller===req){controller=null;active=null;setBusy(false)}}
}
el('settings').onclick=el('model').onclick=()=>el('options').showModal()
el('research').onclick=()=>el('lab').showModal()
for(const b of document.querySelectorAll('.close'))b.onclick=()=>b.closest('dialog').close()
el('new').onclick=clearChat
el('stop').onclick=stop
el('engine').onchange=()=>{
 const local=el('engine').value==='inkling'
 el('model').textContent=local?'Inkling 2 Mini ▾':'SmolLM2 · LoRA ▾'
 el('foot').textContent=local?'Local server · first-claim review':'Runs in this browser · 182 MB on first use'
 el('guardHelp').textContent=local?'Inkling reviews its first claim and can pause below 50%. This estimate is experimental.':'SmolLM2 pauses below 50%. Scores cover only the first 16 tokens.'
 clearChat();el('options').close();updatePrivacy()
}
el('engine').value='inkling'
if(localApp){
 el('model').textContent='Inkling 2 Mini ▾';el('foot').textContent='Local server · first-claim review';el('guardHelp').textContent='Inkling reviews the first claim and can pause below 50%.'
 el('availability').textContent='Inkling needs its own local server on port 8670. Switching models starts a new chat.'
}
document.querySelector('form').onsubmit=e=>{e.preventDefault();if(!busy){if(send(el('input').value.trim())!==false)el('input').value=''}}
for(const [label,q] of [['Ask about a unit','Name the SI unit for potential difference.'],['Ask about language','What does the word ambiguous mean?'],['Try an abbreviation','What does LDR mean in computing or electronics?']]){
 const b=document.createElement('button');b.textContent=label;b.onclick=()=>send(q);el('examples').append(b)
}
fetch('policy.json').then(r=>r.json()).then(({stats:s})=>{
 for(const [label,m] of [['Combined',s.combined],['Per category',s.family],['Global mean',s.constant],['LoRA review alone',s.review]])el('stats').innerHTML+='<tr><td>'+label+'</td><td>'+m.brier.toFixed(4)+'</td><td>'+m.ece.toFixed(4)+'</td></tr>'
})
clearChat()

