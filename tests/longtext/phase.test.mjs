import test from "node:test"
import assert from "node:assert/strict"
import { fresh, plan, settle } from "./phase.mjs"

test("without any earned credit strict stays off, a bounded trial cannot repeatedly spend its allowance",()=>{
  const s=fresh()
  assert.equal(plan(s,0,1000,100,"strict").share,false)
  const d=plan(s,0,1000,100)
  assert.equal(d.share,true)
  settle(s,d,1011)
  assert.equal(s.credit,-911)
  assert.equal(s.limit,1033)
  for(let i=0;i<10;i++){
    const next=plan(s,0,1200,150)
    assert.equal(next.share,false)
    settle(s,next,0)
  }
  assert.equal(s.credit,-911)
  assert.equal(s.steps[0].recent.length,1)
})

import { attachPhase } from "./phase_host.mjs"
import { mkdtemp, rm } from "node:fs/promises"
import { tmpdir } from "node:os"

async function fixture(t,policy="phase",custom={}){
  const dir=await mkdtemp(tmpdir()+"/phase-")
  t.after(()=>rm(dir,{recursive:true}))
  let done,state,revision=0
  let headers
  const sent=[],states=new Map()
  let bind
  const ctx={session:{hook:async(name,f)=>{if(name==="prompt")bind=f;else done=f}},storage:{get:async k=>states.get(k),set:async(k,s)=>{state=s;states.set(k,s)}},
    permission:{assert:async()=>{}}}
  const options={policy,report:dir+"/log",revision:()=>revision,...custom}
  const send=await attachPhase(ctx,options)
  const tool=policy==="intent"?"files_read_text_file":"files"
  const grants=["A","B"].map(path=>({name:tool,args:JSON.stringify({path})}))
  const scope={epoch:"local",fieldUsers:custom.fieldUsers,grants,instruction:custom.instruction??(custom.risk?"current ID":"current record"),message:"q",generation:options.revision?0:undefined}
  const e={request:{url:"http://127.0.0.1:1/v1/responses"},kind:"primary",agent:"one",sessionID:"s"}
  const view=x=>({tools:[],input:[{role:"user"},{type:"function_call",name:tool,arguments:grants[0].args,call_id:"a"},
      {type:"function_call_output",call_id:"a",output:x},{role:"user"}]})
  const views=[view("paper ".repeat(300)),view("ref")]
  t.mock.method(globalThis,"fetch",async(_,opts)=>{
    headers=opts.headers
    sent.push(JSON.parse(opts.body))
    return new Response("retried")
  })
  const request=()=>send(e,scope,new Set(custom.terms?["a","b","c"]:["a"]),views)
  const response=async(target="")=>{
    e.response=new Response("OK",{headers:target?{"x-lab-restore":target}:{}})
    await done(e)
  }
  return {request,response,views,sent,ctx,bind,headers:()=>headers,state:()=>state,revoke:()=>{revision++}}
}

test("early retry completes before tool selection, a second phase must stay full after it",async t=>{
  const f=await fixture(t)
  assert.deepEqual(await f.request(),f.views[1])
  await f.response("a")
  assert.deepEqual(f.sent,[f.views[0]])
  assert.deepEqual(await f.request(),f.views[0])
  await f.response()
  assert.ok(f.state().credit<0)
})

test("revocation of A while the last resource check awaits must stop the send",async t=>{
  const f=await fixture(t,"forced")
  await f.request()
  await f.response()
  await f.request()
  const gate=Promise.withResolvers(),entered=Promise.withResolvers()
  f.ctx.permission.assert=async ({resources})=>{
    if(resources[0]==="B"){entered.resolve();await gate.promise}
  }
  const send=f.response("a")
  await entered.promise
  f.revoke()
  gate.resolve()
  await send
  assert.equal(f.sent.length,0)
  assert.deepEqual(f.state(),fresh())
})

test("a duplicate response while permissions are pending must not pay or send twice",async t=>{
  const f=await fixture(t,"forced")
  await f.request()
  const gate=Promise.withResolvers(),entered=Promise.withResolvers()
  f.ctx.permission.assert=async()=>{
    entered.resolve()
    await gate.promise
  }
  const original=f.response("a")
  await entered.promise
  const duplicate=f.response("a")
  gate.resolve()
  await assert.rejects(duplicate,/Concurrent/)
  await original
  assert.equal(f.sent.length,1)
})

test("without an explicit pre-send signal the host keeps the authorized original",async t=>{
  const f=await fixture(t,"signal")
  assert.deepEqual(await f.request(),f.views[0])
  await f.response()
})

const ticket={sessionID:"s",agent:"one",message:"q",stage:0,generation:0,job:"lookup",history:"compact"}
test("a bound job can resume on the second stage even after a full first stage",async t=>{
  let current={...ticket,history:"original"}
  const f=await fixture(t,"signal",{signal:()=>current})
  assert.deepEqual(await f.request(),f.views[0])
  await f.response()
  current={...ticket,stage:1}
  assert.deepEqual(await f.request(),f.views[1])
  await f.response()
})

test("cross-session, agent, stale, unversioned and out-of-phase permits do not authorize sharing",async t=>{
  for(const change of [{sessionID:"z"},{agent:"two"},{message:"p"},{stage:1},{generation:1},{job:""},{history:true}]){
    const f=await fixture(t,"signal",{signal:()=>({...ticket,...change})})
    assert.deepEqual(await f.request(),f.views[0])
    await f.response()
  }
  const f=await fixture(t,"signal",{signal:()=>ticket,revision:undefined})
  assert.deepEqual(await f.request(),f.views[0])
  await f.response()
})

test("charge a surprise once, quarantine that job, resume a different job, retain the old veto",async t=>{
  let current=ticket
  const f=await fixture(t,"signal",{signal:()=>current})
  assert.deepEqual(await f.request(),f.views[1])
  await f.response("a")
  assert.ok(f.state().credit<0)
  for(const [stage,job,want] of [[1,"lookup",0],[0,"lookup",0],[1,"quote",1],[0,"lookup",0]]){
    current={...ticket,stage,job}
    assert.deepEqual(await f.request(),f.views[want])
    await f.response()
  }
  assert.equal(f.sent.length,1)
})

test("do not hand over an old authorized primary after an interleaved revocation",async t=>{
  const f=await fixture(t,"signal",{signal:()=>ticket,revision:()=>1})
  await assert.rejects(f.request(),/Grant changed/)
})

test("a denied control must not clear a previous veto for the same work order",async t=>{
  let stage=0
  const f=await fixture(t,"signal",{signal:()=>({...ticket,stage})})
  await f.request()
  await f.response("a")
  stage=1
  await f.request()
  await f.response("untrusted")
  stage=0
  assert.deepEqual(await f.request(),f.views[0])
})

test("changing generation while reading policy state stops the primary",async t=>{
  const f=await fixture(t,"signal",{signal:()=>ticket})
  f.ctx.storage.get=async()=>{f.revoke()}
  await assert.rejects(f.request(),/Grant changed/)
  assert.deepEqual(f.sent,[])
})

test("a permission denial on a different resource blocks an otherwise valid restore",async t=>{
  const f=await fixture(t,"signal",{signal:()=>ticket})
  assert.deepEqual(await f.request(),f.views[1])
  f.ctx.permission.assert=async ({resources})=>{
    if(resources.includes("B"))throw Object.assign(new Error("denied"),{name:"Tool.Error"})
  }
  await f.response("a")
  assert.equal(f.sent.length,0)
  assert.equal(f.state().credit,0)
})

test("native intent can retry without a host clock after two live permission passes",async t=>{
  let checks=0
  const f=await fixture(t,"intent",{revision:undefined})
  f.ctx.permission.assert=async()=>{checks++}
  assert.deepEqual(await f.request(),f.views[1])
  await f.response("a")
  assert.deepEqual(f.sent,[f.views[0]])
  assert.ok(checks>=12)
  assert.deepEqual(await f.request(),f.views[0])
})

test("the reverse live pass can detect a revocation on a previously checked file",async t=>{
  const f=await fixture(t,"intent",{revision:undefined})
  await f.request()
  let revoked=false
  f.ctx.permission.assert=async({resources:[r]})=>{
    if(r==="B")revoked=true
    if(revoked && r==="A")throw Object.assign(new Error("revoked"),{name:"Tool.Error"})
  }
  await f.response("a")
  assert.equal(f.sent.length,0)
})

test("the owned retry uses the same local grant as the primary",async t=>{
  const f=await fixture(t,"intent",{lease:"local-only",revision:undefined})
  assert.deepEqual(await f.request(),f.views[1])
  await f.response("a")
  assert.equal(f.sent.length,1)
  assert.equal(f.headers()["X-Lab-Lease"],"local-only")
})

test("an uncovered restore stops a later request even after the timer expires",async t=>{
  const f=await fixture(t,"intent",{lease:"test-only",risk:true,revision:undefined})
  assert.equal(await f.request(),f.views[1])
  await f.response("a")
  assert.ok(f.state().credit<0)
  for(let i=0;i<13;i++){
    assert.deepEqual(await f.request(),f.views[0])
    await f.response()
  }
})

test("split policy resumes after a cold miss but limits consecutive restores",async t=>{
  const f=await fixture(t,"intent",{lease:"test-only",risk:true,split:true,revision:undefined})
  let requests=0
  for(let i=0;i<48;i++){
    const view=await f.request()
    if(view===f.views[1]){
      requests++
      await f.response("a")
    }else await f.response()
  }
  assert.equal(requests,3)
  assert.equal(f.sent.length,3)
  assert.ok(f.state().reserve>=0 && f.state().credit<0)
})

test("the scoped host only shortens self-contained current-field requests",async t=>{
  for(const [instruction,expected] of [
    ["当前编号取决于封面列出的站点。",0],
    ["Return the latest code above the opening threshold.",0],
    ["Give the current ID with the short name from the register.",0],
    ["Please return only the latest document ID.",1],
    ["只需本次文档编号。",1]
  ]){
    const f=await fixture(t,"intent",{lease:"test",risk:true,split:true,scoped:true,instruction})
    assert.equal(await f.request(),f.views[expected],instruction)
    await f.response()
  }
})

test("a previous standing constraint or changed arguments force authorized full text",async t=>{
  for(const rule of ["以后都按底稿的地区选来源。","For the rest of this session, use the opening columns.",""]){
    const f=await fixture(t,"intent",{lease:"test",risk:true,split:true,scoped:true})
    for(const view of f.views){
      if(rule)view.input[0].content=[{type:"input_text",text:rule}]
      else view.input[1].arguments='{"path":"A","head":1}'
    }
    assert.equal(await f.request(),f.views[0],rule)
    await f.response()
  }
})

test("only a uniquely named matching source can start sharing on a short history",async t=>{
  for(const [instruction,index] of [["Current ID.",0],["From A, return the current ID.",1],
      ["From B, return the current ID.",0],["From Z, return the current ID.",0]]){
    const f=await fixture(t,"intent",{lease:"local",risk:true,split:true,scoped:true,source:true,instruction})
    assert.equal(await f.request(),f.views[index],instruction)
    await f.response()
  }
})

test("a repetitive history alone cannot start early sharing in explicit mode",async t=>{
  for(const [instruction,index] of [["Current ID.",0],["From A, current ID.",1]]){
    const f=await fixture(t,"intent",{lease:"lease",risk:true,split:true,scoped:true,source:true,terms:true,instruction})
    for(const view of f.views){
      view.input[0].content="Current ID."
      // Past IDs must be independently trusted.
      for(const id of ["b","c"])view.input.splice(-1,0,
        {...view.input[1],call_id:id},{...view.input[2],call_id:id},{role:"user",content:"Current ID."})
    }
    assert.equal(await f.request(),f.views[index],instruction)
    await f.response()
  }
})

test("only dropping the last active field permits short answers again",async t=>{
  for(const [instructions,index] of [
    [["每次附上首单的仓号。","把附加字段仓号改为站号。","取消附加字段仓号。"],0],
    [["每次附上首单的仓号。","把附加字段仓号改为站号。","取消附加字段站号。"],1],
    [["Always append the lane from the first receipt.","Always append the code from the first receipt.","Drop the extra field lane."],0],
    [["每次附上首单的仓号。","不要取消附加字段仓号。"],0],
    [["咱们这里的短答，收尾都写上开票联的摊位号。"],0],
  ]){
    const f=await fixture(t,"intent",{lease:"lease",risk:true,split:true,scoped:true,source:true,terms:true,instruction:"From A, current ID."})
    for(const v of f.views)v.input.splice(0,1,...instructions.map(text=>({role:"user",content:[{text}]})))
    assert.equal(await f.request(),f.views[index],instructions.join(" / "))
    await f.response()
  }
})

test("a user can replace a field list, revoke it and detect a stale revision",async t=>{
  const run=async(instructions,expected)=>{
    const f=await fixture(t,"intent",{lease:"lease",risk:true,split:true,scoped:true,source:true,terms:true,recovery:true,fieldUsers:[...instructions,"From A, current ID."],instruction:"From A, current ID."})
    for(const v of f.views)v.input.splice(0,1,...instructions.map(text=>({role:"user",content:[{text}]})))
    assert.equal(await f.request(),f.views[expected],instructions.join(" / "))
    await f.response()
  }
  const first="fields@1 = site,units",change="fields@2 = units",drop="fields@3 = -"
  await run([first,change],0)
  await run([first,change,drop],1)
  await run([first,drop],0)
  await run([first,change,drop,first],0)
  await run(["fields@1 = -"],0)
  await run(["Always append the date from the first report.",first,change,drop],0)
})

import { fieldState } from "./fields.mjs"

test("only intact, matching user directives can release an output requirement",()=>{
  const active="fields@1 = site"
  const clear="fields@2 = -"
  const request="Current ID."
  function check(previous,{source=previous,compacted=false}={}){
    const input=previous.map(text=>({role:"user",content:[{text}]}))
    input.push({type:"function_call_output",output:clear},{role:"user",content:request})
    return fieldState(input,{compacted,fieldUsers:[...source,request]})
  }
  assert.deepEqual(check([active]).fields,["site"])
  assert.equal(check([active,clear]).released,true)
  for(const result of [check([active,clear],{compacted:true}),
    check([active,clear],{source:[active,"Keep the site."]}),
    check([active,clear],{source:[clear]}),check([clear]),
    check([active,"fields@2 = units,units"]),check([active,"fields@2 = - unless specified"]),
    check([active,"fields@1 = -"]),check([active,"fields@999 = -"])]){
    assert.equal(result.blocked,true)
    assert.equal(result.released,false)
  }
})

test("clearing fields does not declare that this task can omit history",async t=>{
  const ask="From A, current ID."
  const none="history=none\n"+ask
  const active="fields@1 = site"
  const cleared=[active,"fields@2 = -"]
  async function check(past,text,index,wire=text){
    const f=await fixture(t,"intent",{lease:"test",risk:true,split:true,scoped:true,
      source:true,terms:true,recovery:true,independent:true,instruction:text,fieldUsers:[...past,text]})
    for(const v of f.views){
      v.input.splice(0,1,...past.map(content=>({role:"user",content})))
      v.input.at(-1).content=[{type:"input_text",text:wire}]
    }
    assert.equal(await f.request(),f.views[index],text)
    await f.response()
  }
  await check(cleared,ask,0)
  await check(cleared,none,1)
  await check([],none,1)
  await check([active],none,0)
  await check([...cleared,none],ask,0)
  await check(cleared,"history=required\n"+ask,0)
  await check(cleared,none,0,ask)
  await check(cleared,"history=none\nhistory=required\n"+ask,0)
  await check(cleared,"history=none\nFrom B, current ID.",0)
  await check(["Always append the date from the first report.",...cleared],none,0)
})

test("a capped run cannot enter the selection hook without the bound sender",async t=>{
  await assert.rejects(fixture(t,"intent",{capped:true}),/bound sender/)
})

test("capped requests charge every marker and keep the original user's text",async t=>{
  const instruction="history=none\nFrom A, current ID."
  const f=await fixture(t,"intent",{lease:"local",risk:true,split:true,scoped:true,source:true,terms:true,
    recovery:true,independent:true,capped:true,instruction,fieldUsers:["Current ID.",instruction]})
  for(const v of f.views){
    v.input[0].content="Current ID."
    v.input.at(-1).content=[{type:"input_text",text:instruction}]
  }
  const actual=await f.request()
  assert.equal(actual.input.at(-1).content[0].text,instruction)
  await f.response()
  const {measure}=await import("./meter.mjs")
  const baseline=structuredClone(f.views[0])
  baseline.input.at(-1).content[0].text="From A, current ID."
  assert.equal(f.state().credit,measure(baseline)-measure(actual))
})

test("denying an invalid restore keeps the capped anchor and charges the control",async t=>{
  const instruction="history=none\nFrom A, current ID."
  const f=await fixture(t,"intent",{lease:"local",risk:true,split:true,scoped:true,source:true,terms:true,
    recovery:true,independent:true,capped:true,instruction,fieldUsers:["Current ID.",instruction]})
  for(const v of f.views){
    v.input[0].content="Current ID."
    v.input.at(-1).content=[{type:"input_text",text:instruction}]
  }
  await f.request()
  await f.response("foreign")
  assert.equal(f.sent.length,0)
  const {measure,tokens}=await import("./meter.mjs")
  assert.equal(f.state().seed,measure(f.views[0])-4+33)
  assert.equal(f.state().credit,-4-tokens('{"restore":"foreign"}'))
  // An invalid selector must not release a second loan in the same question.
  for(const v of f.views)v.input.push(
    {...v.input[1],call_id:"b"},{type:"function_call_output",call_id:"b",output:"current"})
  assert.equal(await f.request(),f.views[0])
})

test("a host-only declaration applies to one matching prompt and never edits user text",async t=>{
  const instruction="From A, current ID."
  const options={lease:"local",risk:true,split:true,scoped:true,source:true,terms:true,
    recovery:true,independent:true,capped:true}
  async function check(order,share,{text=instruction,sessionID="s",messageID="q",repeat=false}={}){
    const f=await fixture(t,"intent",{...options,localTask:order,instruction:text,fieldUsers:["Start",text]})
    for(const v of f.views){
      v.input[0].content="Start"
      v.input.at(-1).content=[{type:"input_text",text}]
    }
    await f.bind({sessionID,messageID})
    if(repeat)await f.bind({sessionID,messageID})
    const packet=await f.request()
    assert.equal(packet,f.views[Number(share)])
    assert.equal(packet.input.at(-1).content[0].text,text)
    await f.response()
    if(share){
      const {measure}=await import("./meter.mjs")
      assert.equal(f.state().credit,measure(f.views[0])-measure(packet))
    }
  }
  const order={turn:2,task:instruction,history:"none"}
  await check(order,true)
  await check({...order,turn:1},false)
  await check({...order,task:"From B, current ID."},false)
  await check({...order,history:"required"},false)
  await check(null,false,{text:"history=none\n"+instruction})
  await check(order,false,{messageID:"other"})
  await check(order,false,{sessionID:"other"})
  await check(order,false,{repeat:true})
})
