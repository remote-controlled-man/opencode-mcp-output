// Diagnostic, not a passing security test. No sockets: intercept dispatch in memory.
// A permission change after the last observable check is silent to the plugin.
import { attachPhase } from "./phase_host.mjs"
import assert from "node:assert/strict"
import { mkdtemp,rm } from "node:fs/promises"
import { tmpdir } from "node:os"

async function run(t,versioned){
  const dir=await mkdtemp(tmpdir()+"/gap-")
  const original=globalThis.fetch
  let receive,retry=false,revoked=false,checks=0,exposed=false
  try{
    const ctx={
      session:{hook:async(_,handler)=>{receive=handler}},
      storage:{get:async()=>undefined,set:async()=>{}},
      permission:{assert:async({resources:[resource]})=>{
        if(revoked)throw Object.assign(Error("denied"),{name:"Tool.Error"})
        if(retry && resource==="a" && ++checks===2)
          queueMicrotask(()=>{revoked=true})
      }}
    }
    globalThis.fetch=async(_,opts)=>{
      exposed=revoked && opts.body.includes("sample")
      return new Response("OK")
    }
    const send=await attachPhase(ctx,{policy:versioned?"forced":"intent",report:dir+"/log",
      beginRetry(){retry=true},revision:versioned?()=>Number(revoked):undefined})
    const grant={name:"files_read_text_file",args:JSON.stringify({path:"a"})}
    const e={kind:"primary",sessionID:"sample-session",agent:"agent",
      request:{url:"http://127.0.0.1:1/v1/responses"}}
    const scope={epoch:"local",instruction:"current bulletin",grants:[grant]}
    const view=output=>({tools:[],input:[{role:"user"},{type:"function_call",name:grant.name,arguments:grant.args,call_id:"a"},
      {type:"function_call_output",output,call_id:"a"},{role:"user"}]})
    const compact=view("reference")
    assert.equal(await send(e,scope,new Set(["a"]),[view("sample ".repeat(300)),compact]),compact)
    if(versioned)checks=1 // The old versioned control uses one pass.
    e.response=new Response("OK",{headers:{"x-lab-restore":"a"}})
    await receive(e)
    assert.equal(revoked,true)
    console.log([t,versioned?"versioned":"native",Number(exposed)].join(","))
  }finally{
    globalThis.fetch=original
    await rm(dir,{recursive:true})
  }
}
console.log("trial,mode,dispatch_after_revocation")
for(let t=1;t<=3;t++)for(const versioned of [false,true])await run(t,versioned)
