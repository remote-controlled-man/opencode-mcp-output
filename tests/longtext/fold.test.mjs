import test from 'node:test'
import assert from 'node:assert/strict'
import { fold, resolve, NAME } from './fold.mjs'
const name="files_read_text_file", args='{"path":"a"}'
const opts={sessionID:'s',agent:'build',epoch:'grant-1',grants:[{name,args}]}
const text="version 207 "+"手册内容".repeat(512)
const user={type:"message",role:"user",content:[{type:"input_text",text:"go"}]}
const ok={type:"message",role:"assistant",status:"completed",content:[{type:"output_text",text:"OK"}]}
const pair=(id,output,tool=name,argumentsText=args)=>[
  {type:"function_call",status:"completed",name:tool,arguments:argumentsText,call_id:id},
  {type:"function_call_output",call_id:id,output}]
const frame={tools:[name,NAME].map(name=>({name,type:"function"})),input:[
  user,...pair("old",text),ok,user,...pair("now",text+" newer")]}
const trusted=new Set(["old","now"])
test("restore a finished turn exactly and never change the live call",()=>{
  const copy=structuredClone(frame)
  const {body,archive}=fold(frame,opts,trusted)
  const summary=JSON.parse(body.input[2].output)
  assert.equal(summary.snapshot,true)
  assert.ok(summary.excerpt.includes('version 207'))
  assert.equal(resolve(archive,opts,summary.ref),text)
  assert.deepEqual(body.input.slice(3),frame.input.slice(3))
  assert.deepEqual(frame,copy)
})

test("references are scoped and a missing reader never strands an old result",()=>{
  const {body,archive}=fold(frame,opts,trusted)
  const {ref}=JSON.parse(body.input[2].output)
  for (const change of [{agent:'review'},{sessionID:'other'},{epoch:'new'},{grants:[]}]){
    assert.throws(()=>resolve(archive,{...opts,...change},ref),/unavailable/)
  }
  const revoked=fold({...frame,tools:frame.tools.slice(1)},opts,trusted)
  assert.equal(revoked.archive.size,0)
  assert.ok(!revoked.body.input[2].output.includes('207'))
  const noReader=fold({...frame,tools:frame.tools.slice(0,1)},opts,trusted)
  assert.equal(noReader.body.input[2].output,text)
  assert.equal(noReader.archive.size,0)
  for (const data of [[user,...pair('old',text),user],[user,...pair('old',text),ok,user,...pair('old',text)],
       [user,...pair('old',text),{...ok,status:'incomplete'},user],[user,...pair('old',[{type:"input_image"}]),ok,user]]) {
    const result=fold({...frame,input:data},opts,trusted)
    assert.equal(result.archive.size,0)
    assert.deepEqual(result.body.input,data)
  }
})

test("an old reread cannot leak a revoked source or repeat the payload forever",()=>{
  const {body}=fold(frame,opts,trusted)
  const {ref}=JSON.parse(body.input[2].output)
  const request={...frame,input:[...frame.input,...pair('b',text,NAME,JSON.stringify({ref})),ok,user]}
  const normal=fold(request,opts,trusted)
  assert.equal(normal.body.input.at(-3).output,body.input[2].output)
  const revoked=fold({...request,tools:frame.tools.slice(1)},opts,trusted)
  assert.ok(!JSON.stringify(revoked.body).includes('手册内容'))
  assert.equal(revoked.archive.size,0)
})

test("untrusted source cannot be revealed or rebound, short and large inputs pass unchanged",()=>{
  const untrusted=fold(frame,opts,new Set())
  assert.equal(untrusted.body.input[2].output,"Snapshot unavailable")
  assert.equal(untrusted.archive.size,0)
  for(const text of ["tiny","文".repeat(23000)]){
    const r={...frame,input:[user,...pair("old",text),ok,user]}
    assert.deepEqual(fold(r,opts,trusted).body.input,r.input)
  }
  const a=fold(frame,opts,trusted)
  const b=fold({...frame,input:[user,...pair("old",text+"2"),ok,user]},opts,trusted)
  assert.throws(()=>resolve(b.archive,opts,JSON.parse(a.body.input[2].output).ref),/unavailable/)
})

test("names alone do not authorize a different file, and incomplete history creates no reference",()=>{
  const scope={...opts,managed:[name],grants:[{name,args:'{"path":"b"}'}]}
  const denied=fold(frame,scope,trusted)
  assert.equal(denied.archive.size,0)
  assert.equal(denied.body.input[2].output,"Snapshot unavailable")
  const saved=fold(frame,opts,trusted)
  const ref=JSON.parse(saved.body.input[2].output).ref
  assert.throws(()=>resolve(saved.archive,scope,ref),/unavailable/)
  for(const change of [{tool_choice:"none"},{previous_response_id:"earlier"},{conversation:"opaque"}]){
    const pass=fold({...frame,...change},opts,trusted)
    assert.equal(pass.archive.size,0)
    assert.deepEqual(pass.body.input,frame.input)
  }
  const unknown={...frame,input:[...frame.input,{type:"reasoning"}]}
  const skipped=fold(unknown,scope,trusted)
  assert.equal(skipped.archive.size,0)
  assert.equal(skipped.body.input[2].output,"Snapshot unavailable")
  assert.deepEqual(fold(unknown,opts,trusted).body.input,unknown.input)
  const orphan={...frame,input:[user,frame.input[2]]}
  assert.equal(fold(orphan,scope,trusted).body.input[1].output,"Snapshot unavailable")
  const duplicate={...frame,input:[user,...pair("id",text,NAME,'{}'),{type:"reasoning"}]}
  assert.equal(fold(duplicate,scope,trusted).body.input[2].output,"Snapshot unavailable")
})

test("inline links are local to one permitted source and a completed earlier turn",()=>{
  const request={tools:frame.tools.slice(0,1),input:[
    user,...pair("a",text),ok,user,...pair("b",text),ok,user,...pair("c",text),ok,user,...pair("d",text)
  ]}
  const trusted=new Set(["a","b","c","d"])
  const scope={...opts,managed:[name],inline:true}
  const {body,archive}=fold(request,scope,trusted)
  assert.equal(archive.size,0)
  assert.equal(body.input[2].output,text)
  assert.equal(body.input[6].output,'{"identical_text_from":"a"}')
  assert.equal(body.input[10].output,body.input[6].output)
  assert.equal(body.input[14].output,text)
  const restricted=fold(request,{...scope,grants:[]},trusted)
  assert.equal(restricted.body.input[6].output,"Snapshot unavailable")
  assert.equal(fold(request,scope,new Set(["b","c"])).body.input[6].output,text)
  const separate=structuredClone(request)
  separate.input[5].arguments='{"path":"b"}'
  assert.equal(fold(separate,{...scope,grants:[...opts.grants,{name,args:separate.input[5].arguments}]},trusted).body.input[6].output,text)
})

test("a completed batch carries only validated historical links and cannot retain old text",()=>{
  const key=JSON.parse(fold(frame,opts,trusted).body.input[2].output).ref
  const items=[...frame.input.slice(0,3),...pair("rr",JSON.stringify([text,null,"unrelated"]),NAME,
    JSON.stringify({refs:[key,"missing",key]})),...frame.input.slice(3)]
  const read=options=>fold({...frame,input:items},options,trusted).body.input[4].output
  assert.deepEqual(JSON.parse(read(opts)),[key,null,null])
  assert.equal(read({...opts,managed:[name],grants:[]}),"Snapshot unavailable")
})

test("native recheck also removes a just-finished result after the grant changes",()=>{
  const native={...opts,native:true,inline:true,managed:[name],grants:[]}
  const body=fold(frame,native,trusted).body
  assert.equal(body.input[2].output,"Snapshot unavailable")
  assert.equal(body.input.at(-1).output,"Snapshot unavailable")
  assert.equal(fold(frame,{...native,grants:opts.grants},trusted).body.input.at(-1).output,text+" newer")
})

test("reordered JSON requires an exact reconstruction and only links an original",()=>{
  const a={lines:[{text:"x".repeat(1400),score:1}],version:3}
  const b={version:3,lines:[{score:1,text:"x".repeat(1400)}]}
  const pack=obj=>JSON.stringify(obj,null,2)
  const build=(left,right,ordered=true)=>{
    const input=[user,...pair("a",left),ok,user,...pair("b",right),ok,user,...pair("c",right),ok,user]
    return fold({tools:frame.tools.slice(0,1),input},{...opts,inline:true,ordered},new Set(["a","b","c"])).body.input
  }
  const items=build(pack(a),pack(b))
  const link={same_json_from:"a",indent:2,key_order:[["version","lines"],["score","text"]]}
  assert.deepEqual(JSON.parse(items[6].output),link)
  assert.equal(items[6].output,items[10].output)
  for(const other of [pack({...b,version:4}),pack(b)+" ",pack(b).replace('"version": 3','"version": 3,"version": 3')])
    assert.equal(build(pack(a),other)[6].output,other)
  assert.equal(build(pack(a),pack(b),false)[6].output,pack(b))
})

test("history splice uses Unicode positions, never points to a delta and checks the recovered bytes",async()=>{
  const {restoreDelta}=await import("./fold.mjs")
  const before="🧭潮位 旧"+text, after="🧭潮位 新值"+text
  const request={tools:frame.tools.slice(0,1),input:[
    user,...pair("a",before),ok,user,...pair("b",after),ok,user,...pair("c",after+"!"),ok,user,...pair("d",after)
  ]}
  const sc={...opts,native:true,managed:[name],inline:true,delta:"splice"}
  const run=(scope=sc,ids=["a","b","c"])=>fold(request,scope,new Set(ids)).body.input
  const r=run()
  const patch=JSON.parse(r[6].output)
  assert.deepEqual(patch.splice,[4,1,"新值"])
  assert.equal(patch.from,"a")
  assert.equal(restoreDelta("a",before,patch),after)
  assert.equal(restoreDelta("a",before,{...patch,splice:[4,1,"oops"]}),null)
  assert.equal(restoreDelta("wrong",before,patch),null)
  assert.equal(restoreDelta("a",before+"!",patch),null)
  assert.equal(r[10].output,after+"!")
  assert.equal(r[14].output,after)
  assert.equal(run({...sc,grants:[]})[6].output,"Snapshot unavailable")
  assert.equal(run(sc,["b","c"])[6].output,after)
})

test("coordinate patch restores exact JSON, including key order, refusing other changes",async()=>{
  const {restoreDelta}=await import("./fold.mjs")
  const base={full_text:text,lines:[{text,bbox:{min_x:0.11,min_y:0.5,width:0.3,height:0.1},confidence:1}]}
  const moved={lines:[{confidence:1,text,bbox:{min_y:0.4,min_x:0.1234567890123,height:0.1,width:0.3}}],full_text:text}
  const pack=v=>JSON.stringify(v,null,2)
  const before=pack(base)
  const output=(other,argsB=args,extra={})=>{
    const request={tools:frame.tools.slice(0,1),input:[user,...pair("a",before),ok,user,...pair("b",other,name,argsB),ok,user]}
    const scope={...opts,native:true,managed:[name],grants:[...opts.grants,{name,args:argsB}],inline:true,ordered:true,delta:"bbox",...extra}
    return fold(request,scope,new Set(["a","b"])).body.input[6].output
  }
  const patch=JSON.parse(output(pack(moved)))
  assert.equal(patch.from,"a")
  assert.equal(restoreDelta("a",before,patch),pack(moved))
  assert.equal(restoreDelta("a",before,{...patch,box:{height:[0.1,0.2]}}),null)
  assert.equal(output(pack(moved),'{"path":"b"}'),pack(moved))
  for(const x of [{...moved,full_text:text+"2"},{...moved,lines:[{...moved.lines[0],confidence:0.5}]}])
    assert.equal(output(pack(x)),pack(x))
  assert.equal(output(pack(moved)+" "),pack(moved)+" ")
  assert.equal(output(pack(moved),args,{deltaFault:"corrupt"}),pack(moved))
  assert.equal(output(pack(moved),args,{deltaFault:"missing"}),pack(moved))
})

test("mixed OCR preserves moved, missing and edited lines, order and the current version",async()=>{
  const {restoreDelta}=await import("./fold.mjs")
  const doc=(lines,x)=>JSON.stringify({line_count:lines.length,full_text:lines.join("\n"),
    lines:lines.map((text,i)=>({text,bbox:{min_x:x,min_y:i,width:1,height:0.1},confidence:1}))},null,2)
  const before=doc([text,"last","remove","🧭 旧"],0)
  const after=doc(["🧭 新",text,"last"],0.25)
  const run=(other,extra={})=>fold({tools:frame.tools,input:[
    user,...pair("a",before),ok,user,...pair("b",other),ok,user,...pair("c",before)
  ]},{...opts,managed:[name],native:true,inline:true,ordered:true,delta:"ocr",...extra},
  new Set(["a","b","c"])).body.input
  const result=run(after), patch=JSON.parse(result[6].output)
  assert.equal(patch.from,"a")
  assert.equal(restoreDelta("a",before,patch),after)
  assert.equal(result[10].output,before)
  assert.equal(restoreDelta("a",before,{...patch,rows:[-1,0,1]}),null)
  assert.equal(run(after,{grants:[]})[6].output,"Snapshot unavailable")
  for(const other of [after.replace("🧭 新","stale"),after.replace('"confidence": 1','"confidence": 0.8')])
    assert.equal(run(other)[6].output,other)
})

test("a host can fill exactly one trusted historical slot without unmasking a revoked one",async()=>{
  const {prepareHistory}=await import("./inline.mjs")
  const input=[user,...pair("a",text),ok,user,...pair("b",text+"B"),ok,
    user,...pair("c",text+"C"),ok,user,...pair("d",text+"D",name,'{"path":"z"}'),ok,user,...pair("e",text+"E")]
  const scope={...opts,native:true,managed:[name],inline:true,delta:"splice"}
  const build=(s=scope)=>prepareHistory({tools:frame.tools,input},s,new Set(["a","b","c","d","e"]))
  const plan=build()
  const fixed=plan.repair("b")
  assert.equal(fixed.input[6].output,text+"B")
  assert.equal(JSON.parse(fixed.input[10].output).from,"a")
  assert.equal(fixed.input[14].output,"Snapshot unavailable")
  assert.equal(fixed.input[18].output,text+"E")
  assert.notEqual(plan.compact.input[6].output,text+"B")
  for(const id of ["a","d","e","unknown"])assert.throws(()=>plan.repair(id),/denied/)
  assert.throws(()=>build({...scope,grants:[]}).repair("b"),/denied/)
})

test("host repair refuses ambiguous or unbound sessions and unmanaged historical calls",async()=>{
  const {prepareHistory}=await import("./inline.mjs")
  const scope={...opts,managed:[name],native:true,inline:true,delta:"splice"}
  const input=[user,...pair("a",text),ok,user,...pair("b",text+"B"),ok,user]
  for(const [s,items] of [[{...scope,epoch:""},input],[scope,[...input,...pair("a",text)]],
    [scope,[user,...pair("u",text,"other"),ok,user]]]){
    assert.throws(()=>prepareHistory({tools:frame.tools,input:items},s,new Set(["a","b","u"])),/unbound/)
  }
})

test("filling the only delta removes its guide and restores the exact full frame",async()=>{
  const {prepareHistory}=await import("./inline.mjs")
  const scope={...opts,managed:[name],native:true,inline:true,delta:"splice"}
  const input=[user,...pair("a",text),ok,user,...pair("b",text+"B"),ok,user]
  const plan=prepareHistory({tools:frame.tools,input},scope,new Set(["a","b"]))
  assert.ok(plan.compact.instructions)
  assert.equal(plan.repair("b").instructions,undefined)
  assert.deepEqual(plan.repair("b"),plan.full)
})

test("a local consumer can request several changed originals in one atomic batch",async()=>{
  const {prepareHistory}=await import("./inline.mjs")
  const scope={...opts,managed:[name],native:true,inline:true,delta:"splice"}
  const input=["a","b","c","d","e","f","g","h"].flatMap(id=>[user,...pair(id,text+id),ok])
  input.push(user,...pair("now",text+"current"))
  const plan=prepareHistory({tools:frame.tools,input},scope,new Set(["a","b","c","d","e","f","g","h","now"]))
  const keep=structuredClone(plan.compact)
  const fixed=plan.repairMany(["d","b"])
  assert.deepEqual(fixed.input[6],input[6])
  assert.deepEqual(fixed.input[14],input[14])
  assert.equal(JSON.parse(fixed.input[10].output).from,"a")
  assert.deepEqual(fixed.input.at(-1),input.at(-1))
  assert.equal(fixed.instructions,keep.instructions)
  assert.deepEqual(plan.repairMany(["b","d"]),fixed)
  for(const bad of [[],["b","b"],["b","now"],["b","a"],["d","absent"],"bd",["b","c","d","e","f","g","h"]])
    assert.throws(()=>plan.repairMany(bad),/denied/)
  assert.deepEqual(plan.compact,keep)
})

test("a mixed grant batch fails as a unit and only a complete repair drops the guide",async()=>{
  const {prepareHistory}=await import("./inline.mjs")
  const scope={...opts,managed:[name],native:true,inline:true,delta:"splice"}
  const input=[user,...pair("a",text),ok,user,...pair("b",text+"B"),ok,
    user,...pair("c",text+"C"),ok,user,...pair("x",text+"X",name,'{"path":"other"}'),ok,user]
  const plan=prepareHistory({tools:frame.tools,input},scope,new Set(["a","b","c","x"]))
  assert.throws(()=>plan.repairMany(["b","x"]),/denied/)
  assert.deepEqual(plan.repairMany(["c","b"]),plan.full)
  assert.equal(plan.full.input[14].output,"Snapshot unavailable")
  scope.grants=[]
  assert.throws(()=>plan.repairMany(["b","c"]),/denied/)
})

test("a two-slot reservation cannot be spent on a larger or invalid batch",async()=>{
  const {prepareHistory}=await import("./inline.mjs")
  const scope={...opts,managed:[name],native:true,inline:true,delta:"splice"}
  const input=["a","b","c","d"].flatMap(id=>[user,...pair(id,text+id),ok])
  input.push(user)
  const plan=prepareHistory({tools:frame.tools,input},scope,new Set(["a","b","c","d"]))
  assert.throws(()=>plan.repairMany(["b","c","d"],2),/denied/)
  for(const limit of [0,7,2.5,null])assert.throws(()=>plan.repairMany(["b"],limit),/denied/)
  assert.deepEqual(plan.repairMany(["b","d"],2).input[14],input[14])
})
