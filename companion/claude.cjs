/* Claude Code Stop hook. Only user/assistant text blocks enter the checks. */
const fs=require('node:fs'),path=require('node:path'),os=require('node:os')
const {spawnSync}=require('node:child_process')
const check=require('./context.js')
function historyFor(input){
 const rows=[]
 if(!input.transcript_path)return rows
 const file=fs.realpathSync(input.transcript_path)
 const base=path.resolve(process.env.CLAUDE_CONFIG_DIR||path.join(os.homedir(),'.claude'),'projects')
 if(!file.startsWith(base+path.sep)||!file.endsWith('.jsonl'))return rows
 const messages=new Map()
 for(const line of fs.readFileSync(file,'utf8').split(/\r?\n/)){
  try{
   const item=JSON.parse(line)
   if(item.uuid)messages.set(item.uuid,item)
  }catch{}
 }
 let cursor=Array.from(messages.values()).filter(x=>['assistant','user'].includes(x.type)).at(-1)
 const seen=new Set()
 while(cursor&&!seen.has(cursor.uuid)){
  seen.add(cursor.uuid)
  const m=cursor.message
  if(m&&['user','assistant'].includes(m.role)){
   const content=typeof m.content==='string'?m.content:(m.content||[]).filter(x=>x.type==='text').map(x=>x.text).join('\n')
   if(content)rows.push({role:m.role,content})
  }
  cursor=messages.get(cursor.parentUuid)
 }
 rows.reverse()
 if(rows.at(-1)?.content===input.last_assistant_message)rows.pop()
 return rows
}
function handle(data){
 if(data.hook_event_name!=='Stop'||data.stop_hook_active||!data.last_assistant_message)return {}
 let past=[]
 try{past=historyFor(data)}catch{}
 const issues=check.inspect(past,data.last_assistant_message)
 if(!issues.length)return {}
 const reason=check.correction(issues)
 const warning='Signal Check · '+issues.map(i=>i.note).join(' | ')+'\n'+reason
 if(process.platform==='win32'&&process.argv.includes('--popup')){
  const decision=spawnSync('python',[path.join(__dirname,'confirm.py')],{input:warning,encoding:'utf8',timeout:45000,windowsHide:true})
  if(decision.status===0&&decision.stdout.trim()==='approve')return {decision:'block',reason}
 }
 return {systemMessage:warning,suppressOutput:true}
}
if(require.main===module){
 try{process.stdout.write(JSON.stringify(handle(JSON.parse(fs.readFileSync(0,'utf8')))))}catch{process.stdout.write('{}')}
}
module.exports={handle,historyFor}
