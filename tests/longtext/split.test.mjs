import test from "node:test"
import assert from "node:assert/strict"
import { splitPlan, splitSettle } from "./split.mjs"
import { fresh,settle } from "./phase.mjs"

test("only high confidence opens a reserve, first loss stays in the net total",()=>{
  const s=fresh()
  for(const level of ["medium","low","unknown"])
    assert.equal(splitPlan(s,0,level,967,200).share,false)
  const d=splitPlan(s,0,"high",967,200)
  assert.equal(d.share,true)
  settle(s,d,978)
  splitSettle(s,d,978)
  assert.equal(s.credit,-778)
  assert.equal(s.seed,1000)
  assert.equal(s.reserve,2000)
})

test("retry waits for break-even, reserves a worst-case replay and never resets on a second miss",()=>{
  const s=fresh()
  function execute(i,full,gain,fee=0){
    const d=splitPlan(s,i,"high",full,gain)
    settle(s,d,fee)
    splitSettle(s,d,fee)
    return d.reason
  }
  assert.equal(execute(0,967,200,978),"eligible")
  assert.equal(execute(1,967,200),"pause")
  for(let j=0;j<4;j++)assert.equal(execute(0,967,200),"pause")
  assert.equal(execute(0,2368,400),"cover")
  assert.equal(execute(0,1967,200),"price")
  assert.equal(execute(0,2367,400,2378),"probe")
  assert.equal(s.reserve,22)
  assert.equal(s.credit,-2756)
  for(let j=0;j<12;j++)assert.ok(["pause","cover"].includes(execute(0,967,200)))
})
