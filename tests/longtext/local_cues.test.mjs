import test from "node:test"
import assert from "node:assert/strict"
import { normalize } from "./local_cues.mjs"
import { infer } from "./intent.mjs"

const input=[{type:"function_call",name:"fetch_fetch",call_id:"a"},
  {type:"function_call_output",call_id:"a",output:"current"},{role:"user"}]
const cue=(s,prior)=>infer(normalize(s,prior),input,0,new Set(["a"]))
test("negated history and an actual requirement in another clause are distinct",()=>{
  for(const text of ["只查当前值，不要引用历史","Latest ID only, no comparison with previous entries."])
    assert.equal(cue(text),"eligible")
  for(const text of ["不能忽略上次的原文，只看最新不够","Current and previous, do not skip the original","最新值不必引用历史，但核对前一版"])
    assert.notEqual(cue(text),"eligible")
})

test("only an explicit continuation may inherit the last user task",()=>{
  assert.equal(cue("同样处理","只查当前编号"),"eligible")
  assert.equal(cue("Same again.","Latest number only"),"eligible")
  assert.notEqual(cue("同样处理","核对历史"),"eligible")
  assert.notEqual(cue("继续"),"eligible")
  assert.notEqual(cue("Compare today's value against that one"),"eligible")
})

test("one final probe after a second miss costs four full turns and a stronger price threshold",async()=>{
  const {decide,feedback}=await import("./intent.mjs")
  const state={misses:1,retry:true,cool:0}
  feedback(state,0,"probe",1211,true)
  for(let i=0;i<4;i++){
    assert.equal(decide(state,0,"eligible",1200,200,true),"pause")
    feedback(state,0,"pause",0,true)
  }
  assert.equal(decide(state,0,"eligible",1200,149,true),"price")
  assert.equal(decide(state,0,"eligible",1200,150,true),"probe")
  feedback(state,0,"probe",1211,true)
  assert.equal(decide(state,0,"eligible",1200,200,true),"stop")
})
