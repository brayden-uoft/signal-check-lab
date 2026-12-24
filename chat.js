const pct=n=>(100*n).toFixed(1)+'%'
let worker=null,busy=false,historyTurns=[],active=null
const log=el('chat')
function scrollChat(){log.scrollTop=log.scrollHeight}
function line(text,cls='msg'){
 const d=document.createElement('div')
 d.className=cls;d.textContent=text;log.append(d);scrollChat();return d
}
function setBusy(v){
 busy=v;el('stop').hidden=!v
 for(const b of document.querySelectorAll('#examples button, #send, .msg button'))b.disabled=v
}
function stop(){
 if(worker)worker.terminate()
 worker=null
 if(active)active.note.textContent='Generation stopped'
 active=null;setBusy(false)
}
function clearChat(){
 if(busy)stop();historyTurns=[];values={};mode='';log.replaceChildren()
 el('input').value=''
 displayScore(null,'Send a question to see the hidden-state estimate.')
 line('Ask me to explain a concept, expand an acronym or work through a circuit calculation.')
}
function displayScore(score,text){
 el('score').textContent=score===null?'—':pct(score)
 el('bar').value=score||0;el('caption').textContent=text
}
function remember(q,text){historyTurns.push(['user',q],['assistant',text]);historyTurns=historyTurns.slice(-4)}
function draft(q,history,force=false){
 if(busy)return
 setBusy(true)
 const note=line('Preparing model…','note')
 const bubble=line('')
 active={note,bubble}
 function fail(reason){
  note.textContent='Model unavailable';bubble.textContent=reason+' Try a desktop browser with WebAssembly and check access to Hugging Face and jsDelivr.'
  active=null;stop()
 }
 if(!worker)worker=new Worker('generate.js',{type:'module'})
 worker.onerror=e=>fail(e.message||'Could not start inference.')
 worker.onmessage=({data:m})=>{
  if(m.error){fail(m.error);return}
  if(m.status)note.textContent=m.status
  if(m.score!==undefined){
   const text='Estimated short-answer success · exploratory outside the benchmark.'
   displayScore(m.score,text)
   note.textContent='SmolLM2 · '+pct(m.score)+' head score'+(force?' · unverified draft':'')
  }
  if(m.text!==undefined)bubble.textContent=m.text
  if(m.done){
   if(m.abstain){
    note.classList.add('warn')
    bubble.textContent='ABSTAIN · My score is below the 45% cutoff. I would verify this with a reference before relying on it.'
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
 worker.postMessage({q,history,force,guard:el('guard').checked})
}
function send(q){
 if(busy||!q)return
 line(q,'msg user')
 const result=el('useTools').checked?answer(q):''
 const direct=/^(DERIVE|ASK|CHECK INPUT|RETRIEVE)/.test(result)
 const conceptual=/\b(explain|why|describe|define|what does|si unit|full form|stand for|meaning|difference between)\b/i.test(q)
 if(direct&&!conceptual){
  line('Circuit tools · '+(mode||'reference'),'note');line(result)
  displayScore(null,'Tool response. No language-model prediction was made.')
  remember(q,result)
  return
 }
 mode='';values={}
 displayScore(null,'Waiting for the prompt hidden state…')
 draft(q,historyTurns.slice())
}
el('useTools').onchange=()=>{mode='';values={}}
el('reset').onclick=clearChat
el('stop').onclick=stop
document.querySelector('form').onsubmit=e=>{e.preventDefault();if(!busy){send(el('input').value.trim());el('input').value=''}}
for(const [name,q] of [['SI units','What is the SI unit of resistance?'],['Explain PWM','Explain pulse width modulation in two sentences.'],['PCB delay','What is the propagation delay of my PCB?'],['Test uncertainty','What is the full form of MOSFET?']]){
 const b=document.createElement('button');b.textContent=name;b.onclick=()=>{clearChat();send(q)};el('examples').append(b)
}
clearChat()
Promise.all(['probe.json','trials.json'].map(u=>fetch(u).then(r=>r.json()))).then(([{stats:s},trials])=>{
 el('summary').textContent='Correct on '+s.correct+'/192 before abstention. At the 45% cutoff, '+s.right+'/'+s.kept+' retained answers passed ('+pct(s.right/s.kept)+').'
 for(const [label,m] of [['Hidden only',s.head],['Train mean',s.constant],['Type mean',s.byKind]]){
 el('stats').innerHTML+='<tr><td>'+label+'</td><td>'+m.brier.toFixed(4)+'</td><td>'+m.ece.toFixed(4)+'</td></tr>'
 }
 el('delta').textContent='Brier improvement '+(s.constant.brier-s.head.brier).toFixed(4)+' · clustered 95% bootstrap interval ['+s.ci.map(x=>x.toFixed(4)).join(', ')+']'
 el('bins').innerHTML='<p>Accuracy by fraction retained</p>'+s.coverage.map((x,i)=>((i+1)*25)+'% kept · '+pct(x)+' correct<progress max="1" value="'+x+'"></progress>').join('')+'<p>Mean score → observed accuracy</p>'+s.head.bins.map(([n,a,b])=>pct(a)+' → '+pct(b)+' · n='+n+'<br>').join('')
 el('bins').innerHTML+='<p>Type mean uses a separate constant for each question family. It is a diagnostic baseline only.</p>';let i=0
 function show(){
 const r=trials[i];el('question').textContent=r.q
 el('result').textContent=(r.y?'Pass':'Miss')+' · '+pct(r.score)+' predicted · expected '+r.truth+'\n'+r.text
 }
 el('next').onclick=()=>{i=(i+1)%trials.length;show()};show()
}).catch(()=>el('summary').textContent='Could not load benchmark data.')

