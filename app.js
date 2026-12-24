const el=id=>document.getElementById(id)
let mode='',values={}
function message(s,user=false){
 const d=document.createElement('div')
 d.className='msg'+(user?' user':'')
 d.textContent=s
 el('chat').append(d)
 el('chat').scrollTop=el('chat').scrollHeight
}
const tasks={
 delay:[['length','effective permittivity'],(l,e)=>[l*Math.sqrt(e)/299.792458,'ns','t = L√εeff / c · one-way, uniform lossless approximation']],
 voltage:[['current','resistance'],(i,r)=>[i*r,'V','V = IR · DC resistor']],
 power:[['voltage','current'],(v,i)=>[v*i,'W','P = VI · DC']],
 period:[['frequency'],f=>[1000/f,'ns','T = 1 / f']]
}
const units={length:'mm',current:'A',resistance:'Ω',voltage:'V',frequency:'MHz','effective permittivity':''}
function answer(raw){
 const s=raw.toLowerCase()
 if(/datasheet|part number|manufacturer|rated|maximum|stackup|stack-up/.test(s))return 'RETRIEVE · Please provide the part number and datasheet or board stackup. I cannot look up specifications here.'
 if(/what is (a |the )?(ohm.s law|propagation delay|power|period)\??$/.test(s)&&!s.includes('pcb'))return 'KNOW · '+(s.includes('ohm')?'Ohm’s law relates voltage, current and resistance for an ohmic conductor. V = IR.':s.includes('delay')?'Propagation delay is the time a signal takes to travel between two points.':s.includes('power')?'Power is energy transferred per unit time, measured in watts.':'Period is the duration of one cycle. T = 1/f.')
 const kind=/delay|pcb|trace/.test(s)?'delay':/power|watt/.test(s)?'power':/period|clock/.test(s)?'period':/voltage|ohm.s law/.test(s)?'voltage':''
 if(kind&&kind!==mode){mode=kind;values={}}
 const found={}
 for(const [,n,u] of s.matchAll(/(-?\d*\.?\d+)\s*(mm|cm|inches|inch|in|mhz|m|amps?|a|ohms?|v|volts?|Ω|ω)(?![a-z])/gi)){
 if(['mm','cm','m','in','inch','inches'].includes(u))found.length=n*({mm:1,cm:10,m:1000}[u]||25.4)
 else found[u==='mhz'?'frequency':u.startsWith('a')?'current':u.startsWith('v')?'voltage':'resistance']=+n
 }
 const e=s.match(/(?:ε\s*eff|eeff|er\b|permittivity|dielectric(?: constant)?|d[k])\s*(?:is|of|=|:)?\s*(-?\d*\.?\d+)/)
 if(e)found['effective permittivity']=+e[1]
 if(mode==='delay'&&!e&&/^\d*\.?\d+$/.test(s))found['effective permittivity']=+s
 if(!mode||(!kind&&!Object.keys(found).length)||/\d[eE][+-]?\d/.test(s))return 'ABSTAIN · I can handle trace delay, DC voltage, DC power and clock period. Please use decimal values with supported units.'
 const [keys,calc]=tasks[mode]
 if(Object.keys(found).some(k=>!keys.includes(k))||Object.values(found).some(n=>!Number.isFinite(n)||n<=0)||found['effective permittivity']<1)return 'CHECK INPUT · Use positive values in the indicated units and εeff ≥ 1.'
 Object.assign(values,found)
 const missing=keys.filter(k=>values[k]==null)
 const known=keys.filter(k=>values[k]!=null).map(k=>k+' '+Number(values[k].toPrecision(6))+' '+units[k]).join(' · ')
 if(missing.length)return 'ASK · To calculate '+mode+', please provide '+missing.map(k=>k==='effective permittivity'?'effective dielectric constant (εeff)':k+' ('+units[k]+')').join(' and ')+'.\n'+known
 const [n,u,f]=calc(...keys.map(k=>values[k]))
 return 'DERIVE · '+Number(n.toPrecision(5))+' '+u+'\n'+f+'\n'+known
}
function send(q){message(q,true);message(answer(q))}
function reset(){mode='';values={};el('chat').replaceChildren()}
el('reset').onclick=reset
document.querySelector('form').onsubmit=e=>{e.preventDefault();send(el('input').value.trim());el('input').value=''}
;['What is the propagation delay of my PCB?','DC power at 5 V and 2 A','What is Ohm’s law?','Find my IC datasheet'].forEach((q,i)=>{
 const b=document.createElement('button');b.textContent=['PCB delay','Power','Ohm’s law','Datasheet'][i];b.onclick=()=>{reset();send(q)};el('examples').append(b)
 if(!i)send(q)
})
const pct=x=>(100*x).toFixed(1)+'%'
fetch('lab.json').then(r=>r.json()).then(({items,w,bias,temp,metrics})=>{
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
 const name={head:'Hidden head',token:'Token',constant:'Train mean'}[k]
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
