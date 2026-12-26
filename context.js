/* Shared by the browser, the review page and the Claude Code hook. */
const ContextCheck=(()=>{
 function facts(text){
  const map=new Map()
  for(const m of text.matchAll(/\b((?:[a-z][\w-]* ){0,3}[a-z][\w-]*)\s+(?:is|was|equals|will be|costs?)\s+([$£€]?\d+(?:\.\d+)?)\s*(%|hours?|days?|weeks?|minutes?|seconds?|ms|kg|km|USD|MB|GB|watts?|volts?|people|users?|items?)?(?![a-z\d])/gi)){
   const key=m[1].toLowerCase().replace(/^(?:the|a|an|our|my|your|its) /,'').trim()
   if(!key||/^(this|it|that|he|she|there|answer|result|total)$/.test(key))continue
   const unit=(m[3]||'').toLowerCase().replace(/s$/,'')
   map.set(key+'|'+unit,{value:m[2],phrase:m[0].trim()})
  }
  return map
 }
 function compare(history,text){
  const current=facts(text),conflicts=[]
  if(!current.size||/\b(corrected|updated|previously|correction|instead of|changed from)\b/i.test(text))return conflicts
  for(let i=0;i<history.length;i++){
   const earlier=facts(history[i].content)
   for(const [key,now] of current){
    const then=earlier.get(key)
    if(then&&then.value!==now.value)conflicts.push({type:'context',note:'Possible change from message '+(i+1)+' · “'+then.phrase+'” → “'+now.phrase+'”'})
   }
  }
  return conflicts
 }
 function inspect(history,reply){
  const t=typeof Transcript==='undefined'?require('../transcript.js'):Transcript
  const check=typeof evidenceFor==='undefined'?require('../evidence.js').evidenceFor:evidenceFor
  const parts=t.claims(history.filter(m=>m.role==='user').at(-1)?.content||'',reply,history.at(-1)?.content||'')
  const issues=compare(history,reply)
  for(const [j,p] of parts.entries()){
   const position=j+1
   const build=typeof module!=='undefined'?require('../inventory.json'):null
   for(const e of check(p,build,reply))if(e.type==='conflict')issues.push({...e,type:e.note.startsWith('Check arithmetic')?'conflict':'build',position})
   if(p.kind!=='claim')continue
   if(/\b(?:study|survey|research|studies|according to|respondents|patients|users|people|report|participants)\b/i.test(p.text)&&/\d+(?:\.\d+)?%/.test(p.text)&&!/(https?:\/\/|doi:|\[\d+\])/i.test(reply))issues.push({type:'source',position,note:'Statistic without a visible source in segment '+position})
   if(/\b(guaranteed|definitely|always|never|absolutely certain)\b/i.test(p.text)&&/\b(every|all|guaranteed|definitely)\b/i.test(p.text))issues.push({type:'absolute',position,note:'Strong certainty in segment '+position})
   if(/\b(I (?:cannot|can’t|can't) verify|I (?:am not|['’]m not) sure|I may be wrong|I am unsure)\b/i.test(p.text))issues.push({type:'uncertain',position,note:'Explicit uncertainty in segment '+position})
  }
  return issues
 }
 function correction(issues){
  const types=new Set(issues.map(i=>i.type))
  const loc=issues.filter(i=>i.position).slice(0,4).map(i=>i.position).join(', ')
  return ['Please audit your previous response against our conversation'+(loc?' (especially segments '+loc+', counting sentences and list items)':'')+'.',
   types.has('conflict')?'Recalculate the arithmetic step by step. Distinguish quoted mistakes from your own conclusions.':'',
   types.has('context')?'Compare the numbers with the earlier messages and explain any change in assumptions.':'',
   types.has('build')?'Check the linked assets and when the model actually downloads against the site build. Correct any unsupported claims.':'',
   types.has('source')?'Provide a checkable primary source for each statistic or retract it.':'',
   types.has('uncertain')||types.has('absolute')||types.has('model')?'Explain what supports the uncertain claims and qualify anything you cannot verify.':'',
   'Give a concise correction, or explain why no change is needed. Do not take any external actions.'].filter(Boolean).join(' ')
 }
 return {compare,inspect,correction}
})()
if(typeof module!=='undefined')module.exports=ContextCheck
