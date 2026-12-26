import test from "node:test"
import assert from "node:assert/strict"
import { confidence } from "./confidence.mjs"

test("confidence distinguishes explicit current tasks from risky denials and references",()=>{
  for(const s of ["只需本次文档编号。","Extract the current document code."])
    assert.equal(confidence("eligible",s),"high")
  for(const s of ["查当前编号时，不是说不用看旧版。","Check the latest changes against it.","取本次数据之前，先用刚才那项的抬头确定目标。"])
    assert.equal(confidence("eligible",s),"low")
  assert.equal(confidence("eligible","Latest ID only, do not compare."),"medium")
  for(const cue of ["parameter","unsupported","original","unknown"])
    assert.equal(confidence(cue,"只需本次文档编号。"),"low")
})

test("an unfunded repeat stays off, a paid-for probe can resume without borrowing",async()=>{
  const {budget,observe}=await import("./confidence.mjs")
  const state={credit:0}
  assert.equal(budget(state,0,"medium",1000,200),"cover")
  assert.equal(budget(state,0,"high",1000,200),"eligible")
  state.credit=-811
  observe(state,0,"eligible",1011,1000,200)
  for(let i=0;i<12;i++){
    const reason=budget(state,0,"high",1000,200)
    assert.ok(["pause","cover"].includes(reason))
    observe(state,0,reason,0,1000,200)
  }
  assert.equal(budget(state,0,"high",1000,200),"cover")
  const warm={credit:3000}
  observe(warm,0,"eligible",1011,1000,200)
  assert.equal(budget(warm,1,"high",1000,200),"pause")
  assert.equal(budget(warm,0,"high",1000,200),"pause")
  observe(warm,0,"pause",0,1000,200)
  assert.equal(budget(warm,0,"high",1000,200),"probe")
  assert.equal(budget({...warm,credit:832},0,"high",1000,200),"cover")
  assert.equal(budget({...warm,credit:833},0,"high",1000,200),"probe")
  observe(warm,0,"probe",0,1000,200)
  assert.equal(budget(warm,1,"high",1000,200),"eligible")
})
