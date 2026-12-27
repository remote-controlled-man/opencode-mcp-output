import {test} from "node:test"
import assert from "node:assert/strict"
import {scopeKey} from "./fold.mjs"
import {plan} from "./dependency.mjs"

const task="From one, Extract the current document code."
const request=task+" Include records 2, 6 and the previous 2."
function fixture(text=request,after=true){
  const name="fetch_fetch",args='{"url":"http://localhost/one.html"}'
  const scope={sessionID:"a",agent:"build",epoch:"7",native:true,inline:true,delta:"splice",
    grants:[{name,args}],managed:[name],fieldUsers:[task,"fields@1 = site",task,task,task,task,text]}
  const trusted={key:scopeKey(scope),ids:new Set()}
  const input=[]
  for(const [i,line] of scope.fieldUsers.entries()){
    input.push({role:"user",type:"message",content:[{type:"input_text",text:line}]})
    if(i===6 && !after)break
    const call_id="c"+(i+1)
    trusted.ids.add(call_id)
    input.push({type:"function_call",name,arguments:args,call_id,status:"completed"},
      {type:"function_call_output",call_id,output:"页".repeat(1200)+call_id},
      ...i===6?[]:[{type:"message",role:"assistant",status:"completed",content:[{type:"output_text",text:"OK"}]}])
  }
  return [{input,tools:[{type:"function",name}]},scope,trusted]
}

test("merge the field anchor, ordinals and overlapping tail, excluding live data",()=>{
  for(const after of [false,true]){
    const args=fixture(request,after)
    const copy=structuredClone(args[0])
    const p=plan(...args)
    assert.deepEqual(p.required,["c1","c2","c5","c6"])
    assert.deepEqual(p.added,["c2","c5","c6"])
    assert.deepEqual(p.ids,["c3","c4"])
    assert.deepEqual(args[0],copy)
    for(const [i,x] of copy.input.entries())
      if(x.type!=="function_call_output" || !p.ids.includes(x.call_id))assert.deepEqual(p.packet.input[i],x)
  }
})
test("cancel only fields, infer a sole implicit resource only after the call",()=>{
  const line="本次文档编号。另附第4、5条和最近2条原文。"
  for(const after of [false,true]){
    const args=fixture(line,after)
    args[1].fieldUsers[3]=args[0].input[12].content[0].text="fields@2 = -"
    const p=plan(...args)
    if(after)assert.deepEqual(p.required,["c4","c5","c6"])
    else assert.deepEqual(p.packet,args[0])
  }
})

test("unknown constraints, sources, gaps and aliases preserve authorized originals",()=>{
  for(const text of [task+" Include records 7.",task+" Include records 2 unless 5 changed.",
    "Show the current code and use the usual dates.",request.replace("one","two")])
    assert.equal(plan(...fixture(text)).why,"task")
  for(const mutate of [
    ([,s])=>s.compacted=true,
    ([,s])=>s.fieldUsers[6]=task,
    ([r])=>r.input[0].content[0].text="Always use the prior filters",
    ([r,s])=>s.fieldUsers[0]=r.input[0].content[0].text="Always use the prior filters",
    ([r,s])=>s.fieldUsers[1]=r.input[4].content[0].text="fields@1 = price",
    ([r])=>r.input[2].output=r.input[6].output,
    ([,s])=>s.grants.push({...s.grants[0]}),
    ([r])=>r.input.splice(1,2)
  ]){
    const args=fixture()
    mutate(args)
    assert.deepEqual(plan(...args).packet,args[0])
  }
})

test("reject foreign bindings, unknown calls and revoked or mismatched tools even on fallback",()=>{
  for(const mutate of [
    ([,s])=>s.epoch="8",([,s])=>s.agent="read",([,s])=>s.sessionID="b",
    ([,,t])=>t.ids.delete("c4"),([,,t])=>t.ids.delete("c7"),
    ([r])=>r.input[5].arguments="{}",([r])=>r.input.at(-2).arguments="{}",
    ([r])=>r.tools=[],([,s])=>s.grants=[]
  ]){
    const args=fixture("unclear")
    mutate(args)
    assert.throws(()=>plan(...args),/Unbound|denied/)
  }
})
test("a late repair cannot erase prefills, request a live item or borrow a restored slot",()=>{
  const args=fixture()
  const p=plan(...args)
  for(const ids of [["c2"],["c3","c7"],["c3","c3"],[]])
    assert.throws(()=>p.retry(ids),/denied/)
  const next=p.retry(["c3"])
  for(const [i,x] of args[0].input.entries())
    if(x.call_id!=="c4")assert.deepEqual(next.input[i],x)
  assert.deepEqual(p.retry(["c3","c4"]),args[0])
})
test("invalidate the entire late candidate if an earlier grant or the binding changed",()=>{
  for(const mutate of [
    ([,s])=>s.epoch="9",
    ([,,t])=>t.ids.delete("c2"),
    ([,s])=>s.grants.splice(0),
    ([r])=>r.tools.splice(0)
  ]){
    const args=fixture()
    const p=plan(...args)
    mutate(args)
    assert.throws(()=>p.retry(["c3"]),/denied/)
  }
})
test("only a completed call can bind a current field revision to its resource",()=>{
  for(const [command,required] of [["fields@2 = units",["c1"]],["fields@2 = -",[]]]){
    assert.deepEqual(plan(...fixture(command,false)).packet,fixture(command,false)[0])
    const p=plan(...fixture(command))
    assert.equal(p.why,"edit")
    assert.deepEqual(p.required,required)
  }
  for(const cmd of ["fields@3 = -","fields@2 = price","fields@2 = site\nInclude it."]){
    const a=fixture(cmd)
    assert.deepEqual(plan(...a).packet,a[0])
  }
})
