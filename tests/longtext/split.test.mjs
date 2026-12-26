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

test("a growing history can borrow retry cover after release, without increasing total exposure",()=>{
  const s=fresh()
  const first=splitPlan(s,0,"high",967,100)
  settle(s,first,0)
  splitSettle(s,first,0)
  assert.equal(splitPlan(s,0,"high",2467,500).reason,"cover")
  const d=splitPlan(s,0,"high",2467,500,true)
  assert.equal(d.share,true)
  assert.equal(d.advance,900)
  settle(s,d,2500)
  splitSettle(s,d,2500)
  assert.equal(s.credit,-1900)
  assert.equal(s.reserve,1100)
  s.cool=0
  assert.equal(splitPlan(s,0,"high",1967,500,true).reason,"cover")
})

test("release cannot reset a spent seed, exceed the combined cap or rescue a tiny benefit",()=>{
  const s=fresh()
  const d=splitPlan(s,0,"high",967,100)
  settle(s,d,0)
  splitSettle(s,d,0)
  for(const [cost,gain] of [[1967,200],[3967,899]]){
    assert.equal(splitPlan(s,1,"high",cost,gain,true).reason,"cover")
  }
  assert.equal(splitPlan(s,0,"low",2467,500,true).share,false)
  const boundary=splitPlan(s,1,"high",3967,900,true)
  assert.equal(boundary.advance,2000)
  settle(s,boundary,4000)
  splitSettle(s,boundary,4000)
  assert.deepEqual([s.seed,s.credit,s.reserve],[1000,-3000,0])
  for(let q=0;q<12;q++)for(const i of [0,1]){
    const attempt=splitPlan(s,i,"high",967,300,true)
    assert.equal(attempt.share,false)
    settle(s,attempt,0)
    splitSettle(s,attempt,0)
  }
})
