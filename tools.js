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
const extra={
 current:[['voltage','resistance'],(v,r)=>[v/r,'A','I = V/R · DC']],
 resistance:[['voltage','current'],(v,i)=>[v/i,'Ω','R = V/I · DC']],
 frequency:[['period'],t=>[1000/t,'MHz','f = 1/T']],
 tau:[['resistance','capacitance'],(r,c)=>[r*c/1000,'µs','τ = RC · first-order circuit']],
 cutoff:[['resistance','capacitance'],(r,c)=>[1e9/(2*Math.PI*r*c),'Hz','fc = 1/(2πRC) · unloaded RC low-pass']]
}
Object.assign(tasks,extra)
Object.assign(units,{period:'ns',capacitance:'nF'})
const scales={
 length:{mm:1,cm:10,m:1000,inch:25.4,inches:25.4,in:25.4},
 voltage:{v:1,mv:.001,volt:1,volts:1},
 current:{a:1,ma:.001,ua:1e-6,amp:1,amps:1},
 resistance:{ohm:1,ohms:1,'ω':1,kohm:1000,kohms:1000,'kω':1000},
 frequency:{hz:1e-6,khz:.001,mhz:1,ghz:1000},
 period:{ns:1,us:1000,ms:1e6,s:1e9},
 capacitance:{pf:.001,nf:1,uf:1000}
}
const lookup=Object.fromEntries(Object.entries(scales).flatMap(([k,o])=>Object.entries(o).map(([u,f])=>[u,[k,f]])))
const quantity=new RegExp('(-?\\d*\\.?\\d+)\\s*('+Object.keys(lookup).join('|')+')(?![a-zω])','g')
const abstain='ABSTAIN · I can’t reliably answer that. Try a single circuit concept or a calculation from the supported list.'
function answer(raw){
 const s=raw.toLowerCase().replace(/[µμ]/g,'u').replace(/k\s+ohm/g,'kohm')
 const {k,p,a,r,match}=infer(s)
 el('route').textContent='Neural prediction · '+k+' / '+a.toLowerCase()+' · '+Math.round(100*r)+'% action score'
 const found={}
 for(const [,n,u] of s.matchAll(quantity)){
 const [key,f]=lookup[u]
 if(key in found)return 'ASK · I see two values for '+key+'. Please send one value at a time.'
 found[key]=n*f
 }
 const e=s.match(/(?:ε\s*eff|eeff|permittivity|dielectric(?: constant)?)\s*(?:is|of|=|:)?\s*(-?\d*\.?\d+)/)
 if(e)found['effective permittivity']=+e[1]
 if(mode==='delay'&&!e&&/^\d*\.?\d+$/.test(s))found['effective permittivity']=+s
 const has=Object.keys(found).length>0
 const follow=mode&&has&&/^(?:actually |use |change (?:it )?to |make (?:it )?|sorry |it.s |the length is |length |length is |now |instead |my trace is )*(?:-?[.\d]|ε|eeff|effective|permittivity|dielectric)/.test(s)
 if(follow)el('route').textContent='Continuing · '+mode+' · using earlier inputs'
 if(!follow){
 mode='';values={}
 if(/datasheet|stack.?up|manufacturer|rated|part number/.test(s)||a==='RETRIEVE'&&r>.7&&match>.45&&/spec|manual|component|maximum|look up/.test(s))return 'RETRIEVE · Please provide a datasheet, part number or board stackup. I cannot look up specifications here.'
 const domain=/\b(pcb|trace|delay|flight time|power|wattage|voltage|current|amperage|resistance|resistor|period|clock|cycle time|frequency|rc|tau|time constant|cutoff|ohm.s?|ohms|impedance|decoupling|bypass|aliasing|sampling|nyquist|capacitance|capacitors?|inductance|inductors?|pwm|pulse width|duty cycle|ground loops?|pullup|pull.down|pull.up|potential difference)\b/
 if(!domain.test(s))return abstain
 if(a==='ABSTAIN'||k==='other'||p<.68||match<.42||/fix |repair|safe|mains|medical|simulate|design |debug|diagnose|compare |failure|\bac\b|three.phase|battery life/.test(s))return abstain
 if(a==='KNOW'&&!has&&!/\bmy\b|calculat|estimate|compute|how much/.test(s)&&r>.55)return 'KNOW · '+router.definitions[k]
 if(!Object.hasOwn(tasks,k)||(!has&&a!=='CALC'&& !/\bmy\b/.test(s)))return abstain
 mode=k
 }
 if(/\d[eE][+-]?\d|\d,\d|\d\s*\/\s*\d/.test(s))return 'CHECK INPUT · Use ordinary decimals with units.'
 const [keys,calc]=tasks[mode]
 if(Object.keys(found).some(k=>!keys.includes(k))||Object.values(found).some(n=>!Number.isFinite(n)||n<=0)||found['effective permittivity']<1)return 'CHECK INPUT · For '+mode+' provide positive '+keys.join(' and ')+' with supported units. Use εeff ≥ 1 for delay.'
 Object.assign(values,found)
 const missing=keys.filter(k=>values[k]==null)
 const known=keys.filter(k=>values[k]!=null).map(k=>k+' '+Number(values[k].toPrecision(6))+' '+units[k]).join(' · ')
 if(missing.length)return 'ASK · To calculate '+mode+', please provide '+missing.map(k=>k==='effective permittivity'?'effective dielectric constant (εeff)':k+' ('+units[k]+')').join(' and ')+'.\n'+known
 const [n,u,f]=calc(...keys.map(k=>values[k]))
 if(!Number.isFinite(n)||n<=0)return abstain
 return 'DERIVE · '+Number(n.toPrecision(5))+' '+u+'\n'+f+'\n'+known
}
