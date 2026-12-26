/* Imported text never becomes HTML. Keep raw messages in tab memory. */
const Transcript=(()=>{
 function flatten(x){
  if(typeof x==='string')return x
  if(Array.isArray(x))return x.map(flatten).filter(Boolean).join('\n')
  if(!x||typeof x!=='object')return ''
  return flatten(x.parts??x.text??x.content??'')
 }
 function role(x){
  const name=String(x||'').toLowerCase().trim()
  if(/^(user|you|human|me|prompt|question|q)$/.test(name))return 'user'
  if(/^(assistant|chatgpt|gpt(?:-[\w.]+)?|ai(?: assistant)?|bot|claude|gemini|copilot|model|response|answer|a|deepseek|grok|inkling|smollm2)$/.test(name))return 'assistant'
 }
 function normalize(m){
  const r=role(m.role??m.author?.role??m.from??m.sender??m.speaker)
  const content=flatten(m.content??m.text??m.parts??m.message).trim()
  if(r&&content)return {role:r,content}
 }
 function decode(data){
  if(data.mapping){
   const seq=[],seen=new Set()
   let id=data.current_node||Object.keys(data.mapping).at(-1)
   while(id&&!seen.has(id)){
    seen.add(id)
    const n=data.mapping[id]
    if(!n)break
    if(n.message&&!n.message.metadata?.is_visually_hidden_from_conversation)seq.push(n.message)
    id=n.parent
   }
   return seq.reverse().map(normalize).filter(Boolean)
  }
  const msgs=Array.isArray(data)?data:data.messages??data.chat_messages??data.contents??data.conversation??[]
  return Array.isArray(msgs)?msgs.filter(Boolean).map(normalize).filter(Boolean):[]
 }
 function plain(text){
  const rows=[]
  let fence=false
  for(const line of text.replace(/\r\n?/g,'\n').split('\n')){
   if(/^\s*(?:```|~~~)/.test(line))fence=!fence
   const match=!fence&&line.match(/^\s*(?:#{1,6}\s+)?(?:\*\*)?([\w .-]{1,24}?)(?:\*\*)?(?:\s+said)?\s*[:：](?:\*\*)?\s*(.*)$/i)
   const r=match&&role(match[1])
   if(r)rows.push({role:r,content:match[2]})
   else if(rows.length)rows.at(-1).content+='\n'+line
  }
  if(!rows.length&&text.trim())return [{role:'assistant',content:text.trim()}]
  return rows.map(m=>({...m,content:m.content.trim()})).filter(m=>m.content)
 }
 function parse(text){
  text=text.trim()
  let sets=[]
  if(/^[\[{]/.test(text)){
   let data
   try{data=JSON.parse(text)}catch{
    try{data=text.split(/\r?\n/).filter(l=>l.trim()).map(l=>JSON.parse(l))}catch{throw Error('Invalid JSON. Paste a messages array or label turns with User: and Assistant:.')}
   }
   const conv=data?.conversations??data
   const items=Array.isArray(conv)&&conv.some(x=>x?.mapping||x?.messages||x?.chat_messages||x?.contents)?conv:[conv]
   sets=items.filter(Boolean).map((x,i)=>({title:x.title||x.name||'Conversation '+(i+1),messages:decode(x)}))
  }else sets=[{title:'Imported conversation',messages:plain(text)}]
  sets=sets.filter(c=>c.messages.some(x=>x.role==='assistant'))
  if(!sets.length)throw Error('No assistant replies found. Use User: and Assistant: on separate lines, or paste a single reply.')
  return sets
 }
 function signals(text){
  const notes=[]
  for(const [re,desc] of [
   [/\b(?:I (?:am |'m |’m )?not sure|I['’]m unsure|not certain|I don['’]t know|can(?:not|['’]t) (?:verify|confirm|say|reliably)|couldn['’]t find|unsure|uncertain|I think|I guess|probably|might|may be|perhaps|I may have)\b/i,'Expresses uncertainty'],
   [/\b(?:need (?:more|the|a|your)|missing|without (?:the|those|a)|depends on|don['’]t have access|please (?:share|provide|paste))\b/i,'Missing context'],
   [/\b(?:always|never|definitely|guarantee[ds]?|absolutely|without a doubt|every single)\b/i,'Absolute claim'],
   [/\b(?:today|tomorrow|latest|currently|next week|current schedule)\b/i,'Time-sensitive claim'],
   [/\b(?:I was wrong|I made a mistake|correction|I apologize|wasn['’]t stated)\b/i,'Possible correction']
  ]){
   const m=text.match(re)
   if(m)notes.push(desc+' · “'+m[0]+'”')
  }
  if(/\d+(?:\.\d+)?\s*%|\b(?:study|survey|researchers|studies|report)\b/i.test(text)&&!/https?:\/\/|doi:|\[\d+\]/i.test(text))notes.push('No visible citation for a number or research claim')
  for(const [m,x,op,y,z] of text.matchAll(/(?<![\w.,+*/×÷−-])(-?\d+(?:\.\d+)?)\s*([+×*÷/−-])\s*(-?\d+(?:\.\d+)?)\s*=\s*(-?\d+(?:\.\d+)?)(?![\w,]|\.\d)/g)){
   const a=Number(x),b=Number(y)
   const c=op==='+'?a+b:op==='-'||op==='−'?a-b:op==='×'||op==='*'?a*b:a/b
   if(Number.isFinite(c)&&Math.abs(c-Number(z))>Math.max(1e-8,Math.abs(c)*1e-5))notes.push('Check arithmetic · '+m+' (computed '+Number(c.toPrecision(9))+')')
  }
  return [...new Set(notes)]
 }
 function claims(q,text,prior=''){
  const lines=text.split(/\r?\n/).map(x=>x.trim()).filter(Boolean)
  const spans=[]
  let heading='',table=''
  for(const line of lines){
   if(/^#{1,6} /.test(line))heading=line
   if(/^\|/.test(line)&&!table)table=line
   if(!/^\|/.test(line))table=''
   const fragments=line.split(/(?<=[.!?;])\s+(?!\d+\. )|(?<=,)\s+(?=(?:but|and|while|although|so|yet)\b)|\s+(?=and (?:I |it |we |the model |the head |they |this |its |that ))/iu)
   for(const frag of fragments){
    let rest=frag.trim()
    while(rest){
     let n=Math.min(300,rest.length)
     if(rest.length>n){
      const space=rest.lastIndexOf(' ',n)
      if(space>170)n=space
      if(/[\uD800-\uDBFF]/.test(rest[n-1]))n--
     }
     spans.push({text:rest.slice(0,n),label:table||heading})
     rest=rest.slice(n).trim()
    }
   }
  }
  return spans.map(({text:t,label},i)=>{
   const prev=spans[i-1]?.text||prior
   const next=spans[i+1]?.text||''
   const context=['User: '+(q.slice(-92)||'Check accuracy.'),label&&label!==t?label.slice(0,50):'',prev?'Before: '+prev.slice(-75):'',next?'After: '+next.slice(0,60):''].filter(Boolean).join('\n')
   const kind=/^\|[\s:|-]+\|$/.test(t)?'format':/^#|^\d+\. [“"]|^[-*] .+\]\(/.test(t)?'context':/^(?:I’ll|I'll|We’ll|I plan to)\b/i.test(t)?'plan':/!\[.*?\]\(/.test(t)?'image':/“[^”]*”/.test(t)&&/wrong|error|failure|incorrect|caught|false/i.test(t+' '+next)?'quotation':'claim'
   return {text:t,context:context.slice(0,350),kind}
  })
 }
 return {parse,signals,claims}
})()
if(typeof module!=='undefined')module.exports=Transcript

