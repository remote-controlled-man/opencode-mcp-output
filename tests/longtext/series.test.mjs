import test from "node:test"
import assert from "node:assert/strict"
import { mkdtemp,rm,readFile } from "node:fs/promises"
import { tmpdir } from "node:os"
import { attach } from "./local_pause.mjs"
import { initial } from "./pause.mjs"
import { measure,tokens } from "./meter.mjs"

async function exercise(t,policy,requests,{revoke=false,state={...initial(),credit:50000}}={}){
  const folder=await mkdtemp(tmpdir()+"/repeat-")
  t.after(()=>rm(folder,{recursive:true}))
  let done,next
  const sent=[],report=folder+"/log"
  const ctx={session:{hook:async(_,f)=>{done=f}},
    storage:{get:async()=>state,set:async(k,v)=>{next=v}},
    permission:{assert:async({resources})=>{
      if(revoke && sent.length && resources[0]==="A")throw Object.assign(Error(),{name:"Tool.Error"})
    }}}
  const sender=await attach(ctx,{policy,report})
  const arg='{"path":"A"}'
  const scope={epoch:"one",grants:[{name:"file",args:arg}]}
  const ids=["a","b","c"]
  const build=full=>({tools:[{description:"tool ".repeat(500)}],input:[{role:"user"},...ids.flatMap(id=>[
    {type:"function_call",name:"file",call_id:id,arguments:arg},
    {type:"function_call_output",call_id:id,output:full?(id+" ").repeat(120):"ref"}
  ]),{role:"user"}]})
  const views=[build(true),build(false)]
  const reply=i=>new Response("OK",{headers:requests[i]?{"x-lab-restore":requests[i]}:{}})
  const e={sessionID:"s",agent:"a",kind:"primary",request:{url:"http://127.0.0.1:1/v1/responses"},response:reply(0)}
  t.mock.method(globalThis,"fetch",async(_,options)=>{
    sent.push(JSON.parse(options.body))
    return reply(sent.length)
  })
  const first=await sender(e,scope,new Set(ids),views)
  const second=await sender(e,scope,new Set(ids),views)
  await done(e)
  const event=JSON.parse((await readFile(report,"utf8")).trim().split("\n").at(-1))
  return {first,second,views,sent,next,event}
}

test("consecutive requests pin every previous original and pay for each full context",async t=>{
  const {sent,views,event}=await exercise(t,"serial",["a","b","c"])
  assert.equal(sent.length,3)
  for(let h=0;h<3;h++)for(let j=0;j<=h;j++)
    assert.deepEqual(sent[h].input[2*j+2],views[0].input[2*j+2])
  assert.deepEqual(sent[2],views[0])
  assert.equal(event.extra,sent.reduce((n,v,i)=>n+measure(v)+tokens(JSON.stringify({restore:"abc"[i]}))+1,0))
})

test("a revocation between replays stops the chain and charges the already sent request",async t=>{
  const {sent,event,next}=await exercise(t,"serial",["a","b"],{revoke:true})
  assert.equal(sent.length,1)
  assert.equal(event.denied,true)
  assert.deepEqual(next,initial())
  assert.equal(event.extra,measure(sent[0])+tokens('{"restore":"a"}')+1)
  assert.equal(event.blockedControl,tokens('{"restore":"b"}'))
})

test("first-only never exposes the second prompt, rapid pays for one full retry then probes after one skipped turn",async t=>{
  const base=await exercise(t,"first",[])
  assert.deepEqual(base.first,base.views[1])
  assert.deepEqual(base.second,base.views[0])
  t.mock.restoreAll()
  const miss=await exercise(t,"rapid",["b"])
  assert.deepEqual(miss.sent,[miss.views[0]])
  assert.equal(miss.next.wait,1)
  t.mock.restoreAll()
  const skip=await exercise(t,"rapid",[],{state:miss.next})
  assert.deepEqual(skip.second,skip.views[0])
  assert.deepEqual(skip.next.recent,miss.next.recent)
  t.mock.restoreAll()
  const recover=await exercise(t,"rapid",[],{state:skip.next})
  assert.equal(recover.event.d.mode,"probe")
  assert.deepEqual(recover.second,recover.views[1])
  assert.equal(recover.next.strikes,0)
  t.mock.restoreAll()
  const cold=await exercise(t,"rapid",[],{state:initial()})
  assert.deepEqual(cold.second,cold.views[0])
})

test("a repeated or unknown selector cannot send another copy",async t=>{
  const duplicate=await exercise(t,"serial",["a","a"])
  assert.equal(duplicate.sent.length,1)
  assert.equal(duplicate.event.denied,true)
  t.mock.restoreAll()
  const unknown=await exercise(t,"serial",["unknown"])
  assert.equal(unknown.sent.length,0)
  assert.equal(unknown.event.denied,true)
})
