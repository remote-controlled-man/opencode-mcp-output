import test from "node:test"
import assert from "node:assert/strict"
import { decide, settle, initial } from "./pause.mjs"

test("never spend credit on a late retry before earning it",()=>{
  let s=initial()
  const ask=()=>decide(s,1000,300,200,"reserve")
  assert.equal(ask().mode,"cover")
  s=settle(s,ask(),0)
  assert.equal(s.credit,300)
  s=settle(s,ask(),0)
  assert.equal(s.credit,600)
  const trial=ask()
  assert.equal(trial.mode,"share")
  s=settle(s,trial,1007)
  assert.equal(s.credit,93)
  assert.ok(s.wait>0)
})

test("skipped turns cannot dilute observed misses; successful probe resumes",()=>{
  let s={...initial(),credit:40000}
  const take=cost=>{
    const d=decide(s,1000,300,200,"reserve")
    s=settle(s,d,cost)
    return d.mode
  }
  assert.equal(take(620),"share")
  assert.equal(take(0),"cool")
  assert.equal(s.recent.length,1)
  assert.equal(take(0),"cool")
  assert.equal(take(800),"probe")
  assert.equal(s.wait,4)
  for(let i=0;i<4;i++) assert.equal(take(0),"cool")
  assert.equal(take(0),"probe")
  assert.equal(take(0),"share")
  assert.equal(s.strikes,0)
})

test("recent paid cost and frequency both affect suspension",()=>{
  const update=(recent,cost)=>{
    const s={...initial(),credit:6000,recent}
    return settle(s,decide(s,1000,400,200),cost)
  }
  assert.equal(update([0,0,0],600).wait,0)
  assert.equal(update([0,0,0],950).wait,2)
  assert.equal(update([400,0,0],600).wait,2)
  assert.equal(update([],150).wait,0)
  assert.equal(decide({...initial(),wait:1},1500,200,300,"pause").first,0)
  assert.throws(()=>settle(initial(),decide(initial(),1000,1,2),99))
})

test("host matches independent o200k count and rejects forbidden or live restore",async()=>{
  const {measure,choose}=await import("./meter.mjs")
  assert.equal(measure({tools:[],input:[{role:"user",content:"码头 <|endoftext|> 🧭 713"}]}),28)
  const view=x=>({tools:[],input:[{role:"user"},{type:"function_call_output",call_id:"a",output:x},{role:"user"}]})
  const all=view("value ".repeat(500)),brief=view("short")
  assert.equal(choose([all,brief]).index,1)
  assert.equal(choose([all,brief],"a").index,0)
  assert.throws(()=>choose([all,brief],"b"))
  assert.throws(()=>choose([view("Snapshot unavailable"),brief],"a"))
  assert.throws(()=>choose([{input:all.input.slice(0,2),tools:[]}],"a"))
})

test("revoke after a shared response forbids retry and cannot count as a clean probe",async()=>{
  const {attach}=await import("./local_pause.mjs")
  const {mkdtemp,rm}=await import("node:fs/promises")
  const {tmpdir}=await import("node:os")
  const folder=await mkdtemp(tmpdir()+"/scope-")
  try{
    let done,stored,asserts=0
    const ctx={session:{hook:async(_,fn)=>{done=fn}},
      storage:{get:async()=>({...initial(),credit:50000,strikes:1}),set:async(k,v)=>{stored=v}},
      permission:{assert:async({resources})=>{
        asserts++
        if(resources[0]==="A")throw Object.assign(Error("revoked"),{name:"Tool.Error"})
      }}}
    const sender=await attach(ctx,{policy:"reserve",report:folder+"/metrics"})
    const scope={epoch:"same",grants:[{name:"files",args:'{"path":"A"}'}]}
    const e={sessionID:"first",agent:"one",kind:"primary",request:{url:"http://127.0.0.1:1/v1/responses"},
      response:new Response("OK",{headers:{"x-lab-restore":"a"}})}
    const build=output=>({tools:[],input:[{role:"user"},
      {type:"function_call",name:"files",arguments:scope.grants[0].args,call_id:"a"},
      {type:"function_call_output",call_id:"a",output},{role:"user"}]})
    for(let i=0;i<2;i++)await sender(e,scope,new Set(["a"]),[build("abc ".repeat(400)),build("ref")])
    await done(e)
    assert.equal(asserts,2)
    assert.deepEqual(stored,initial())
  }finally{await rm(folder,{recursive:true})}
})
