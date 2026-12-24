function send(q){message(q,true);message(answer(q))}
function reset(){mode='';values={};el('chat').replaceChildren();el('route').textContent=''}
el('reset').onclick=reset
document.querySelector('form').onsubmit=e=>{e.preventDefault();send(el('input').value.trim());el('input').value=''}
;['What is the propagation delay of my PCB?','DC power at 5 V and 2 A','What is Ohm’s law?','Find my IC datasheet'].forEach((q,i)=>{
 const b=document.createElement('button');b.textContent=['PCB delay','Power','Ohm’s law','Datasheet'][i];b.onclick=()=>{reset();send(q)};el('examples').append(b)
 if(!i)send(q)
})
const pct=x=>(100*x).toFixed(1)+'%'
fetch('hybrid.json').then(r=>r.json()).then(({items,w,bias,temp,metrics})=>{
 let i=0
 function show(){
 const r=items[i],score=1/(1+Math.exp(-r.h.reduce((s,x,j)=>s+x*w[j],bias)/temp))
 el('count').textContent=r.topic+' · '+(i+1)+' / '+items.length
 el('question').textContent=r.q.replace(' Yes or No:','')
 el('estimate').textContent='Model says '+(r.pred?'Yes':'No')+' · '+pct(score)+' estimated correct'
 el('bar').value=score
 el('result').textContent='Token confidence '+pct(r.prob)
 el('reveal').onclick=()=>el('result').textContent=(r.pred===r.truth?'Correct':'Incorrect')+' · '+r.topic+' = '+Number(r.value.toPrecision(7))+' '+r.unit
 }
 show();el('next').onclick=()=>{i=(i+1)%items.length;show()}
 el('coverage').innerHTML='<tr><th>Keep</th><th>25%</th><th>50%</th><th>75%</th><th>100%</th></tr>'
 for(const [k,m] of Object.entries(metrics)){
 const name={head:'Hybrid',numeric:'Numbers',hidden:'Hidden only',token:'Token',constant:'Train mean'}[k]
 el('stats').innerHTML+='<tr><td>'+name+'</td><td>'+m.brier.toFixed(4)+'</td><td>'+m.ece.toFixed(4)+'</td></tr>'
 if(k!=='constant')el('coverage').innerHTML+='<tr><td>'+name+'</td>'+m.coverage.map(x=>'<td>'+pct(x)+'</td>').join('')+'</tr>'
 for(const [n,a,b] of m.bins)el('bins').innerHTML+=name+' · n='+n+'<br>'+pct(a)+' → '+pct(b)+'<progress max="1" value="'+b+'"></progress>'
 }
}).catch(()=>el('question').textContent='Could not load trials. Serve this folder via HTTP.')
if(location.hostname==='127.0.0.1'&&location.port==='8765'){
 const btn=document.createElement('button')
 btn.textContent='Score last question with Pythia'
 el('reset').after(btn)
 btn.onclick=async()=>{
 const q=Array.from(document.querySelectorAll('.user')).at(-1)?.textContent
 if(!q||! /^(is|are|can|does|do|will|would|should|has)\b/i.test(q))return message('Enter a Yes/No question first, e.g. Is the power for 5 V at 2 A above 9 W?')
 try{
 const r=await (await fetch('/predict',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({q})})).json()
 message('PYTHIA · '+(r.pred?'Yes':'No')+' · head estimate '+pct(r.score)+' · token confidence '+pct(r.prob)+'\nUnverified. Calibration was tested only on synthetic threshold questions.')
 }catch{message('Start serve.py and use a question under 300 characters.')}
 }
}
