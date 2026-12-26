const vm=require('node:vm'),fs=require('node:fs'),assert=require('node:assert/strict')
for(const local of [true,false]){
 const elements={}
 const getElementById=id=>elements[id]??={value:'',append(){},replaceChildren(){},close(){},showModal(){this.open=true}}
 const calls=[]
 const ctx={location:local?{hostname:'127.0.0.1',port:'8770'}:{hostname:'brayden-uoft.github.io'},document:{getElementById,createElement:()=>({}),querySelector:()=>({}),querySelectorAll:()=>[]},fetch:url=>{calls.push(url);return new Promise(()=>{})},AbortController}
 vm.runInNewContext(fs.readFileSync('demo.js','utf8'),ctx)
 assert.equal(elements.engine.value,'inkling')
 ctx.send('What is an ampere?')
 assert.equal(calls.includes('/inkling'),local)
 if(!local)assert.equal(elements.connect.open,true)
}
console.log('Default selection, local request and public handoff passed')
