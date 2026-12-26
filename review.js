const views={review:'review',examples:'examplesPage',ask:'ask'}
let sets=[],cards=[],library=[],generation=0,filter='all',state='idle',model='inkling',pending=null,reviewer=null,abortReview=null
const node=(tag,cls,text)=>{const n=document.createElement(tag);if(cls)n.className=cls;if(text!==undefined)n.textContent=text;return n}
const cutoff=()=>parseInt(el('threshold').value)/100
function updatePrivacy(){
 el('privacy').textContent=el('engine').value==='inkling'?'Claims go to Inkling on this computer · No public server':'Processed in your browser · First review downloads a 182 MB model'
}
function navigate(name){
 if(!views[name])name='review'
 if(name==='ask'&&state==='running')pauseReview()
 for(const [key,id] of Object.entries(views))el(id).hidden=key!==name
 for(const tab of document.querySelectorAll('[data-view]')){
  if(tab.dataset.view===name)tab.setAttribute('aria-current','page')
  else tab.removeAttribute('aria-current')
 }
 window.scrollTo(0,0)
}
for(const tab of document.querySelectorAll('[data-view]'))tab.onclick=()=>{location.hash=tab.dataset.view;navigate(tab.dataset.view)}
window.onhashchange=()=>navigate(location.hash.slice(1))
navigate(location.hash.slice(1))
updatePrivacy()
function renderLibrary(){
 const q=el('find').value.trim().toLowerCase(),cat=el('category').value
 const list=el('library');list.replaceChildren()
 for(const entry of library){
  if(cat&&cat!==entry.topic||q&&!JSON.stringify(entry).toLowerCase().includes(q))continue
  const card=node('button','card')
  const small=node('small','',entry.messages.length/2+' replies')
  small.append(node('b','','↗'))
  card.append(node('div','eyebrow',entry.topic),node('b','',entry.title),node('span','',entry.messages[0].content),small)
  card.onclick=()=>{location.hash='review';navigate('review');begin(entry)}
  list.append(card)
 }
 if(!list.children.length)list.append(node('p','','No examples match this search.'))
}
el('find').oninput=el('category').onchange=renderLibrary
fetch('examples.json').then(r=>r.json()).then(entries=>{
 library=entries
 for(const topic of [...new Set(entries.map(e=>e.topic))].sort())el('category').add(new Option(topic,topic))
 renderLibrary()
}).catch(()=>el('library').textContent='Could not load examples. Reload the page.')
el('sample').onclick=()=>{if(library.length)begin(library[1])}
el('upload').onclick=()=>el('file').click()
function resetPick(){sets=[];el('choose').hidden=true;el('importError').textContent=''}
function parseImport(text){
 sets=Transcript.parse(text)
 if(sets.length>1){
  el('thread').replaceChildren(...sets.map((s,i)=>new Option(s.title,i)))
  el('choose').hidden=false
 }
}
async function readFile(file){
 if(!file)return
 resetPick()
 try{
  if(file.size>50*1024*1024)throw Error('Please select a file smaller than 50 MB.')
  if(!/\.(jsonl?|md|txt)$/i.test(file.name))throw Error('Select a .txt, .md, .json or .jsonl file.')
  const text=await file.text()
  parseImport(text)
  el('paste').value=''
  el('paste').placeholder=file.name+' · '+sets.length+' conversation(s) loaded. Click Review conversation.'
 }catch(e){el('importError').textContent=e.message}
 el('file').value=''
}
el('file').onchange=()=>readFile(el('file').files[0])
const originalPlaceholder=el('paste').placeholder
el('paste').oninput=()=>{resetPick();el('paste').placeholder=originalPlaceholder}
el('drop').ondragover=e=>{e.preventDefault();el('drop').classList.add('drag')}
el('drop').ondragleave=()=>el('drop').classList.remove('drag')
el('drop').ondrop=e=>{e.preventDefault();el('drop').classList.remove('drag');readFile(e.dataTransfer.files[0])}
el('analyze').onclick=()=>{
 try{
  if(!sets.length){parseImport(el('paste').value);if(sets.length>1)return}
  begin(sets[sets.length===1?0:Number(el('thread').value)])
 }catch(e){el('importError').textContent=e.message}
}
let inventory=null
const ready=fetch('inventory.json').then(r=>r.json()).then(data=>inventory=data).catch(()=>{})
function makeCard(q,text,index,prior,source,history){
 const turn=node('article','turn')
 if(q)turn.append(node('div','prompt',q))
 const reply=node('div','reply'),head=node('div','row'),badge=node('span','badge pending','Queued')
 head.append(node('strong','','Reply '+index),badge)
 reply.append(head,node('div','bodyText',text))
 const parts=Transcript.claims(q,text,prior)
 applyReference(parts,source)
 for(const part of parts)part.checks=evidenceFor(part,inventory,text)
 const priorChecks=ContextCheck.compare(history,text)
 const issues=parts.flatMap(p=>p.checks).filter(c=>c.type==='conflict')
 const flags=Transcript.signals(text).filter(n=>!n.startsWith('Check arithmetic')).concat(issues.map(i=>i.note),priorChecks.map(i=>i.note))
 for(const reason of flags)reply.append(node('div','reason',reason))
 const notes=node('details')
 notes.append(node('summary','','Inspect '+parts.length+' segments'))
 notes.hidden=true;reply.append(notes);turn.append(reply)
 const jump=node('button')
 jump.onclick=()=>{turn.scrollIntoView({block:'start',behavior:'smooth'});for(const n of el('rail').children)n.classList.toggle('active',n===jump)}
 return {q,text,index,turn,jump,badge,flags,notes,parts,issues,scores:[],score:null}
}
async function begin(entry){
 if(needsLocal('review',()=>begin(entry)))return
 await ready
 if(busy){el('importError').textContent='Finish or stop the current chat answer first.';return}
 pauseReview()
 if(worker){worker.terminate();worker=null}
 model=el('engine').value
 cards=[];filter='all'
 let prompt='',prior=''
 const source=el('source').value
 const history=[]
 for(const message of entry.messages){
  if(message.role==='user'){prompt=message.content;history.push(message);continue}
  cards.push(makeCard(prompt,message.content,cards.length+1,prior,source,history));prior=message.content;history.push(message)
 }
 el('reviewTitle').textContent=entry.title
 el('importer').hidden=true;el('results').hidden=false
 el('timeline').replaceChildren(...cards.map(c=>c.turn));el('rail').replaceChildren(...cards.map(c=>c.jump))
 el('reviewNote').textContent=(model==='inkling'?'Local Inkling':'SmolLM2 in this browser')+' checks every segment with nearby context. The lowest claim score determines the reply flag. Plans, formatting and reported examples are labeled separately. Conflicts take priority. Scores are reviewer opinions, not proof.'
 el('paste').value='';el('source').value='';el('paste').placeholder=originalPlaceholder;resetPick()
 window.scrollTo(0,0);runReview()
}
function refresh(message){
 let count=0,lowCount=0,flagCount=0,visible=0,conflicts=0,units=0,total=0
 for(const c of cards){
  const done=c.scores.length===c.parts.length,low=c.score!==null&&c.score<cutoff(),flagged=low||!!c.flags.length
  if(c.issues.length)conflicts++
  units+=c.scores.length;total+=c.parts.length
  if(done)count++
  if(low||c.issues.length)lowCount++
  if(flagged)flagCount++
  if(done){
   c.badge.className='badge'+(low||c.issues.length?' low':'')
   c.badge.textContent=c.issues.length?'⚑ Evidence conflict':c.score===null?'Context only':(low?'⚑ Low · ':'')+pct(c.score)+' lowest claim'
  }
  c.jump.classList.toggle('flagged',flagged)
  c.jump.textContent='Reply '+c.index+(flagged?' ⚑':'')+'   '+(c.issues.length?'Check':done?(c.score===null?'—':pct(c.score)):'…')
  c.jump.hidden=c.turn.hidden=filter==='low'&&!(low||c.issues.length)||filter==='flag'&&!flagged||filter==='conflict'&&!c.issues.length
  if(!c.turn.hidden)visible++
 }
 el('timeline').classList.toggle('empty',!visible)
 const counts={all:'All '+cards.length,low:'Low or conflict '+lowCount,flag:'Flagged '+flagCount,conflict:'Conflicts '+conflicts}
 for(const b of document.querySelectorAll('[data-filter]')){
  b.textContent=counts[b.dataset.filter]
  b.setAttribute('aria-pressed',b.dataset.filter===filter)
 }
 el('progress').value=units/total
 el('status').textContent=count+' / '+cards.length+' replies · '+units+'/'+total+' segments · '+(message||({running:'Checking replies…',paused:'Paused',done:'Complete',error:'Review interrupted'})[state])
 el('pause').hidden=state==='done'
 el('pause').textContent=state==='running'?'Pause':state==='error'?'Retry':'Resume'
}
for(const b of document.querySelectorAll('[data-filter]'))b.onclick=()=>{filter=b.dataset.filter;refresh();el('reviewControls').scrollIntoView()}
el('threshold').onchange=()=>refresh()
function pauseReview(){
 generation++
 if(reviewer){reviewer.terminate();reviewer=null}
 if(abortReview)abortReview.abort()
 if(pending)pending(Error('Paused'))
 pending=null
 if(state==='running'){state='paused';refresh()}
}
el('replace').onclick=()=>{
 pauseReview();el('timeline').replaceChildren();el('rail').replaceChildren()
 cards=[];state='idle';el('results').hidden=true;el('importer').hidden=false;el('paste').focus();window.scrollTo(0,0)
}
el('pause').onclick=()=>state==='running'?pauseReview():runReview()
async function assess(q,text){
 q=q.slice(-360)||'Is this response accurate on its own?'
 if(model==='inkling'){
  abortReview=new AbortController()
  const r=await fetch('/review',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({q,text}),signal:abortReview.signal})
  if(!r.ok)throw Error('Check the Inkling server on port 8670.')
  return (await r.json()).score
 }
 if(!reviewer)reviewer=new Worker('engine.js',{type:'module'})
 return new Promise((resolve,reject)=>{
  pending=reject
  reviewer.onmessage=({data:d})=>{
   if(d.status)refresh(d.status)
   if(d.error)reject(Error(d.error))
   if(d.done)resolve(d.score)
  }
  reviewer.onerror=()=>reject(Error('Unable to run the browser model.'))
  reviewer.postMessage({q,excerpt:text})
 })
}
async function runReview(){
 if(busy)return
 const id=++generation
 state='running';refresh()
 try{
  for(const c of cards){
   if(c.scores.length===c.parts.length)continue
   c.badge.textContent='Checking…'
   for(const part of c.parts.slice(c.scores.length)){
    const s=await assess(part.context,part.text)
    pending=null
    if(id!==generation)return
    if(!Number.isFinite(s))throw Error('No valid score returned.')
    c.scores.push(s)
    c.notes.hidden=false
    const detail=node('details','segment')
    const caption=node('summary','',c.scores.length+' · '+part.kind+' · '+pct(s)+'  '+part.text)
    detail.append(caption,node('pre','context',part.context))
    for(const check of part.checks)detail.append(node('div','reason',check.note))
    c.notes.append(detail)
    const eligible=['claim','image'].includes(part.kind)
    if(eligible)c.score=c.score===null?s:Math.min(c.score,s)
    if((eligible&&s<cutoff())||part.checks.some(x=>x.type==='conflict'))c.notes.open=true
    refresh()
    if(c.scores.length<c.parts.length)c.badge.textContent='Checking '+c.scores.length+' / '+c.parts.length
   }

   refresh()
  }
  state='done';refresh()
 }catch(e){
  if(id!==generation)return
  if(reviewer)reviewer.terminate()
  reviewer=null;state='error'
  refresh('Review stopped · '+e.message)
 }
}
