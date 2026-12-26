const {spawnSync}=require('node:child_process')
const path=require('node:path')
const hook=path.join(__dirname,'claude.cjs')
const command='"'+process.execPath+'" "'+hook+'" --popup'
const hooks={Stop:[{hooks:[{type:'command',command,timeout:55}]}]}
const result=spawnSync('claude',['--settings',JSON.stringify({hooks})],{stdio:'inherit'})
if(result.error)console.error('Could not start the Claude Code executable. Ensure claude is on PATH.')
process.exitCode=result.status??1
