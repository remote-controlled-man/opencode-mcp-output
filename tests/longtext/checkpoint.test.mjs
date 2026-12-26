import assert from "node:assert/strict"
import test from "node:test"
import { fold, resolve, NAME } from "./fold.mjs"
import { capture, recover, release, checkpoints } from "./checkpoint.mjs"

const name="files_read_text_file", args='{"path":"/synthetic"}'
const scope={sessionID:"one",agent:"build",epoch:"e1",managed:[name],grants:[{name,args}]}
const original="版本 301\n"+"资料".repeat(800)
const user={type:"message",role:"user"}
const pair=[{type:"function_call",status:"completed",name,arguments:args,call_id:"a"},
  {type:"function_call_output",call_id:"a",output:original}]
const tools=[name,NAME].map(name=>({type:"function",name}))
const request={input:[user,...pair],tools}
const trusted=new Set(["a"])
const old=fold({tools,input:[...request.input,
  {type:"message",role:"assistant",status:"completed",content:[{type:"output_text",text:"OK"}]},user]},scope,trusted)
const ref=JSON.parse(old.body.input[2].output).ref
test("after the original disappears the same reference restores only an authorized, fresh checkpoint",()=>{
  const record=capture(request,scope,trusted,100)
  const archive=recover(structuredClone(record),scope,tools,200)
  assert.equal(resolve(archive,scope,ref,200),original)
  for(const change of [{sessionID:"foreign"},{agent:"other"},{epoch:"e2"},{grants:[]}])
    assert.equal(recover(record,{...scope,...change},tools,200).size,0)
  assert.equal(recover(record,scope,tools.slice(1),200).size,0)
  assert.equal(recover(record,scope,tools.slice(0,1),200).size,0)
  assert.equal(recover(record,scope,tools,4_000_000).size,0)
  assert.equal(recover(record,scope,tools,50).size,0)
  assert.equal(capture(request,scope,new Set(),100).length,0)
  const corrupt=structuredClone(record)
  corrupt[0].text+="fake"
  assert.equal(recover(corrupt,scope,tools,200).size,0)
})

test("oldest entries are evicted and a reference expiring during an active request stops working",()=>{
  const input=[user]
  const all=new Set()
  for(let i=0;i<10;i++){
    const call_id="item"+i
    input.push({...pair[0],call_id},{...pair[1],call_id})
    all.add(call_id)
  }
  const rows=capture({input,tools},scope,all,100)
  assert.deepEqual(rows.map(r=>r.call.call_id),Array.from(all).slice(-8))
  const active=recover(rows,scope,tools,200)
  assert.equal(resolve(active,scope,rows[0].ref,300),original)
  assert.throws(()=>resolve(active,scope,rows[0].ref,900100),/unavailable/)
  assert.equal(capture({...request,input:[...input,...pair,...pair]},scope,all,100).length,0)
})

test("a stale authorization cannot release a withdrawn snapshot after waiting",async()=>{
  for(let pass=0;pass<3;pass++){
    for (const change of ["withdraw","replace","expire","notify"]){
      let archive=recover(capture(request,scope,trusted,100),scope,tools,200)
      let now=300,allowed=true,checks=0
      const wait=Promise.withResolvers()
      const pause=Promise.withResolvers()
      const access=async()=>{
        if(!allowed)throw Error("denied")
        if(++checks===(change==="notify"?2:1)){
          wait.resolve()
          await pause.promise
        }
      }
      const job=release(()=>archive,scope,ref,access,()=>now,()=>true)
      await wait.promise
      if(change==="withdraw")allowed=false
      if(change==="replace" || change==="notify")archive=new Map(archive)
      if(change==="expire")now=900100
      pause.resolve()
      await assert.rejects(job,/denied|unavailable/)
    }
  }
})

function fixture() {
  const broken=new Set(), events=[]
  const data=new Map()
  let now=200
  const fail=(op)=>{if(broken.has(op))throw Error("temporary failure")}
  const io={
    async get(k){ fail("get");return structuredClone(data.get(k)) },
    async set(k,v){ fail("set");data.set(k,structuredClone(v)) },
    async remove(k){ fail("remove");data.delete(k) }
  }
  return {io,broken,events,clock:()=>now,tick:t=>now=t,stored:()=>Array.from(data.values()).at(-1)}
}
test("read, write and cleanup faults cannot turn into stale hits",async()=>{
  for(let pass=0;pass<3;pass++){
    const f=fixture()
    const store=checkpoints(f.io,msg=>f.events.push(msg),f.clock)
    const slot="a", rows=capture(request,scope,trusted,100)
    const load=()=>store.load(slot,"here",scope,tools)
    f.broken.add("set")
    assert.equal(await store.save(slot,"here",scope.epoch,rows),false)
    assert.deepEqual(await load(),[])
    f.broken.clear()
    assert.equal(await store.save(slot,"here",scope.epoch,rows),true)
    assert.deepEqual(await load(),rows)
    f.broken.add("get")
    assert.deepEqual(await load(),[])
    f.broken.clear()
    assert.deepEqual(await load(),rows)
    assert.deepEqual(await store.load(slot,"other",scope,tools),[])
    f.stored().rows[0].text+="corrupt"
    assert.deepEqual(await load(),[])
    await store.save(slot,"here",scope.epoch,rows)
    f.tick(900100)
    f.broken.add("remove")
    assert.deepEqual(await load(),[])
    assert.equal(JSON.stringify(f.stored()??{}).includes("资料"),false)
    f.tick(1100000)
    const current=capture(request,scope,trusted,f.clock())
    await store.save(slot,"here",scope.epoch,current)
    f.tick(2100000)
    f.broken.add("set")
    assert.deepEqual(await load(),[])
    assert.ok(f.events.includes("cleanup-failed"))
    assert.equal(f.stored().rows.length,1)
    f.broken.clear()
    assert.deepEqual(await load(),[])
    assert.equal(f.stored(),undefined)
  }
})

test("a delayed purge cannot erase a newer save in this instance",async()=>{
  for(let pass=0;pass<3;pass++){
    const f=fixture(), began=Promise.withResolvers(), resume=Promise.withResolvers()
    const remove=f.io.remove
    f.io.remove=async k=>{began.resolve();await resume.promise;await remove(k)}
    const store=checkpoints(f.io,()=>{},f.clock)
    await store.save("slot","old",scope.epoch,capture(request,scope,trusted,100))
    f.tick(900100)
    const cleaning=store.load("slot","old",scope,tools)
    await began.promise
    const fresh=capture(request,scope,trusted,f.clock())
    const writing=store.save("slot","new",scope.epoch,fresh)
    await Promise.resolve()
    resume.resolve()
    assert.deepEqual(await Promise.all([cleaning,writing]),[[],true])
    assert.deepEqual(await store.load("slot","new",scope,tools),fresh)
  }
})

test("partial expiry, ambiguous commits and a failed purge on epoch change",async()=>{
  for(let pass=0;pass<3;pass++){
    const f=fixture(), store=checkpoints(f.io,()=>{},f.clock)
    const load=()=>store.load("slot","v1",scope,tools)
    const stale=capture(request,scope,trusted,100)
    f.tick(900100)
    const fresh=capture(request,scope,trusted,f.clock())
    await store.save("slot","v1",scope.epoch,[...stale,...fresh])
    f.broken.add("set")
    assert.deepEqual(await load(),[])
    f.broken.clear()
    assert.deepEqual(await load(),fresh)
    assert.deepEqual(f.stored().rows,fresh)
    f.broken.add("remove")
    f.broken.add("set")
    assert.deepEqual(await store.load("slot","v1",{...scope,epoch:"v2"},tools,{epoch:scope.epoch}),[])
    assert.deepEqual(await load(),[])
    f.broken.clear()
    assert.deepEqual(await load(),[])
    assert.equal(f.stored(),undefined)
    const put=f.io.set
    f.io.set=async(...args)=>{await put(...args);throw Error("lost acknowledgement")}
    assert.equal(await store.save("slot","v1",scope.epoch,fresh),false)
    assert.deepEqual(await load(),[])
  }
})

test("a silent revocation at the final await is blocked at synchronous delivery",async()=>{
  for(let pass=0;pass<3;pass++){
    const archive=recover(capture(request,scope,trusted,100),scope,tools,200)
    let n=0,allowed=true
    const decided=Promise.withResolvers(), resume=Promise.withResolvers()
    const task=release(()=>archive,scope,ref,async()=>{
      if(!allowed)throw Error("denied")
      if(++n===2){decided.resolve();await resume.promise}
    },()=>200,()=>allowed)
    await decided.promise
    allowed=false
    resume.resolve()
    await assert.rejects(task,/unavailable/)
    assert.equal(allowed,false)
  }
})

test("deny a live reference when wall time rolls behind its creation",async()=>{
  const archive=recover(capture(request,scope,trusted,100),scope,tools,200)
  let t=200
  await assert.rejects(release(()=>archive,scope,ref,async()=>{t=99},()=>t,()=>true),/unavailable/)
})

test("a delayed purge never targets the new generation in another instance",async()=>{
  for(let pass=0;pass<3;pass++){
    const f=fixture(), began=Promise.withResolvers(), resume=Promise.withResolvers()
    const first=checkpoints(f.io,()=>{},f.clock,"run1"), other=checkpoints(f.io,()=>{},f.clock,"run1")
    await first.save("slot","prior",scope.epoch,capture(request,scope,trusted,100))
    f.tick(900100)
    const remove=f.io.remove
    f.io.remove=async k=>{began.resolve();await resume.promise;await remove(k)}
    const job=first.load("slot","prior",scope,tools)
    await began.promise
    const fresh=capture(request,scope,trusted,f.clock())
    assert.ok(await other.save("slot","next",scope.epoch,fresh))
    resume.resolve()
    await job
    assert.deepEqual(await other.load("slot","next",scope,tools),fresh)
    assert.deepEqual(await first.load("slot","next",scope,tools),fresh)
  }
})

test("failed purge followed by a new authority and clock rollback never revives expired rows",async()=>{
  for(let pass=0;pass<3;pass++){
    const f=fixture(), first=checkpoints(f.io,()=>{},f.clock,"ended")
    f.tick(900100)
    const fresh=capture(request,scope,trusted,f.clock())
    await first.save("slot","prior",scope.epoch,fresh)
    f.tick(1800100)
    f.broken.add("remove")
    f.broken.add("set")
    assert.deepEqual(await first.load("slot","prior",scope,tools),[])
    f.tick(900101)
    assert.deepEqual(await first.load("slot","prior",scope,tools),[])
    const restarted=checkpoints(f.io,()=>{},f.clock)
    assert.deepEqual(await restarted.load("slot","prior",scope,tools),[])
    assert.equal(f.stored().rows.length,1)
    f.broken.clear()
    assert.deepEqual(await restarted.load("slot","prior",scope,tools,{run:"ended"}),[])
    assert.equal(f.stored(),undefined)
  }
})

test("delivery needs a synchronous host decision for this exact grant",async()=>{
  const archive=recover(capture(request,scope,trusted,100),scope,tools,200)
  const read=commit=>release(()=>archive,scope,ref,async()=>{},()=>200,commit)
  await assert.rejects(read(undefined),/unavailable/)
  await assert.rejects(read(async()=>true),/unavailable/)
  await assert.rejects(read(()=>false),/unavailable/)
  assert.equal(await read((s,action,params)=>s===scope && action===name && params===args),original)
})

test("sweep expired inactive generations without deleting current or foreign data",async()=>{
  for(let pass=0;pass<3;pass++){
    const data=new Map()
    let now=100,broken=false
    const events=[]
    const store=checkpoints({
      get:async k=>data.get(k),set:async(k,v)=>data.set(k,v),remove:async k=>data.delete(k),
      scan:async({prefix,after})=>{
        if(broken)throw Error("offline")
        const page=[...data.keys()].filter(k=>k.startsWith(prefix)&&(!after||k>after)).sort()
        const key=page[0]
        return {entries:key?[{key,value:data.get(key)}]:[],next:page.length>1?key:undefined}
      }
    },e=>events.push(e),()=>now,"shared-host")
    const put=(s,id)=>store.save(s,id,scope.epoch,capture(request,scope,trusted,now))
    await put("s","old1")
    await put("s","old2")
    await put("s:other","old1")
    now+=900000
    await put("s","new")
    broken=true
    await store.sweep("s","new")
    assert.ok(events.includes("scan-failed"))
    broken=false
    await store.sweep("s","new")
    assert.equal(data.size,2)
    assert.equal((await store.load("s","new",scope,tools))[0].text,original)
  }
})

test("a stale observer cannot purge the live host's checkpoint by opening it",async()=>{
  for(let pass=0;pass<3;pass++){
    const f=fixture(),owner=checkpoints(f.io,()=>{},f.clock,"current")
    const rows=capture(request,scope,trusted,100)
    await owner.save("s","new",scope.epoch,rows)
    const stale=checkpoints(f.io,()=>{},f.clock,"older")
    assert.deepEqual(await stale.load("s","new",scope,tools),[])
    assert.deepEqual(await owner.load("s","new",scope,tools),rows)
    const oldScope={...scope,epoch:"old"}
    assert.deepEqual(await owner.load("s","new",oldScope,tools),[])
    assert.deepEqual(await owner.load("s","new",scope,tools),rows)
  }
})

test("a batch preserves order, duplicates, invalid and foreign slots without splitting authority",async()=>{
  const {releaseMany}=await import("./checkpoint.mjs")
  const archive=recover(capture(request,scope,trusted,100),scope,tools,200)
  const batch=(refs,commit=()=>true)=>releaseMany(()=>archive,scope,refs,async()=>{},()=>200,commit)
  assert.deepEqual(await batch(["bad",ref,ref]),[null,original,original])
  assert.deepEqual(await batch([ref],()=>false),[null])
  await assert.rejects(batch([]),/batch/)
  await assert.rejects(batch(Array(7).fill(ref)),/batch/)
  await assert.rejects(batch([1]),/batch/)
  const other={...scope,sessionID:"elsewhere"}
  assert.deepEqual(await releaseMany(()=>archive,other,[ref],async()=>{},()=>200,()=>true),[null])
})
test("a prior batch item is checked again after the last authorization wait",async()=>{
  const {releaseMany}=await import("./checkpoint.mjs")
  for(let pass=0;pass<3;pass++){
    let now=200,archive=recover(capture(request,scope,trusted,100),scope,tools,200)
    const next=ref+"b"
    archive.set(next,{...archive.get(ref),text:"second",expires:900300})
    const waiting=Promise.withResolvers(),resume=Promise.withResolvers()
    let calls=0
    const job=releaseMany(()=>archive,scope,[ref,next],async()=>{
      if(++calls===4){waiting.resolve();await resume.promise}
    },()=>now,()=>true)
    await waiting.promise
    now=900100
    resume.resolve()
    assert.deepEqual(await job,[null,"second"])
    await assert.rejects(releaseMany(()=>archive,scope,[next],async()=>{throw Error("rejected")},()=>now,()=>true),/rejected/)
  }
})

test("batch cannot cross a changed active map or a missing final grant",async()=>{
  const {releaseMany}=await import("./checkpoint.mjs")
  let archive=recover(capture(request,scope,trusted,100),scope,tools,200)
  const get=()=>archive
  const replace=async()=>{archive=new Map(archive)}
  assert.deepEqual(await releaseMany(get,scope,[ref,ref],replace,()=>200,()=>true),[null,null])
  assert.deepEqual(await releaseMany(get,scope,[ref],async()=>{},()=>200),[null])
  assert.deepEqual(await releaseMany(get,scope,[ref],async()=>{},()=>200,async()=>true),[null])
})
