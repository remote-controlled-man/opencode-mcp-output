import test from "node:test"
import assert from "node:assert/strict"
import { evidence,accepts } from "./source.mjs"
import { ordinary,standing } from "./scope.mjs"

const grants=["one","two"].map(name=>({name:"fetch_fetch",args:JSON.stringify({url:"https://example.test/"+name+".html"})}))
const user=text=>({role:"user",content:[{text}]})
function choose(sequence,text,stage=0,prior="",allowed=grants){
  const input=[user(prior)]
  const trusted=new Set()
  for(const [i,n] of sequence.entries()){
    if(stage && i===sequence.length-1)input.push(user(text))
    const call_id=String(i)
    trusted.add(call_id)
    input.push({type:"function_call",name:grants[n].name,arguments:grants[n].args,call_id},
      {type:"function_call_output",call_id,output:"result"})
  }
  if(!stage)input.push(user(text))
  return accepts({...evidence(text,input,stage,allowed,trusted),standing:standing(input),
    argsOK:ordinary(input,stage,trusted,allowed)},stage)
}

test("stable pre-call inference never looks at the next call and stops after a switch",()=>{
  const q="Current ID."
  assert.equal(choose([0,0],q),false)
  assert.equal(choose([0,0,1],q,1),true)
  assert.equal(choose([0,0,0],q),true)
  assert.equal(choose([0,1,1,1],q),false)
  assert.equal(choose([0,1,1,1],"From two, current ID."),true)
  assert.equal(choose([0,0,0],"From one, current ID.",0,"",[...grants,grants[0]]),false)
  assert.equal(choose([0,0,1],"From one, current ID.",1),false)
})

test("bounded local formatting keeps the field but not historical modifiers",()=>{
  for(const q of ["Put the current bulletin number in square brackets.",
    "Convert the latest record title to lowercase.","Return the final two digits of today's bulletin ID.",
    "请给当前代码加圆括号。","给本次文档代码加前缀 X。","本次公告编号取末两位。"])
    assert.equal(choose([0,0,0],q),true,q)
  for(const q of ["Prefix the current ID with the opening note.","把当前编号放在首张表的标题后。",
    "Return the final two digits of the latest ID if above the earlier minimum.",
    "给当前编号加前缀 旧编号。","Uppercase the current ID. Add the previous site."])
    assert.equal(choose([0,0,0],q),false,q)
})

test("a house rule is still active when a later request looks local",()=>{
  for(const rule of ["定个行文约定，短答末尾附上首单的柜台号。","A house rule for short answers is to append the opening ticket's desk number.","答题格式固定为先写最早的部门。"]){
    assert.equal(choose([0,0,0],"Current ID.",1,rule),false,rule)
    assert.equal(choose([0,0,0],"From one, latest ID.",0,rule),false,rule)
  }
})
