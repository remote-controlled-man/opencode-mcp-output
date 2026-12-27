// Local study only. The trusted capture owner supplies the ordered user
// inputs, tool bindings and scoped IDs. Planning never authorizes delivery.
import {scopeKey} from "./fold.mjs"
import {fieldState} from "./fields.mjs"
import {prepareHistory} from "./inline.mjs"
import {ordinary} from "./scope.mjs"
import {evidence} from "./source.mjs"

function resolve(text,n,input,stage,scope,ids){
  if(typeof text!=="string" || text.length>256 || /[\r\n]/u.test(text))return
  const en=/^(.+?[.!]) Include records ([1-9]\d{0,3}(?:, [1-9]\d{0,3})*)(?: and the previous ([1-6]))?\.$/u.exec(text)
  const zh=/^(.+?。)另附第([1-9]\d{0,3}(?:、[1-9]\d{0,3})*)条(?:和最近([1-6])条)?原文。$/u.exec(text)
  const match=en??zh
  const info=evidence(match?.[1]??text,input,stage,scope.grants,ids)
  if(!(info.simple || info.format) || info.source==="mismatch")return
  const indices=match?match[2].split(/, |、/u).map(Number):[]
  for(let i=0;i<Number(match?.[3]??0);i++)indices.push(n-i)
  if(indices.some(i=>i<1 || i>n))return
  return {indices,named:info.source==="named"}
}

export function plan(raw,scope,trusted){
  const binding=scopeKey(scope)
  if(trusted.key!==binding)throw Error("Unbound history")
  const {full,compact,ids,repairMany}=prepareHistory(raw,scope,trusted.ids)
  const fallback=why=>({why,packet:full,required:[],added:[],ids:[]})
  const input=full.input
  const changed=[]
  for(const [i,x] of input.entries()){
    if(x.type!=="function_call_output")continue
    if(!trusted.ids.has(x.call_id) || typeof x.output!=="string" ||
       x.output==="Snapshot unavailable")throw Error("Delivery denied")
    if(compact.input[i].output!==x.output)changed.push(x.call_id)
  }
  // The independent decoder and price bound here cover deltas only.
  if(changed.length!==ids.length)return fallback("alias")
  if(scope.grants.length!==1)return fallback("source")
  const users=input.filter(x=>x.role==="user")
  const u=input.lastIndexOf(users.at(-1))
  const history=input.slice(0,u).filter(x=>x.type==="function_call_output")
  const stage=Number(input.some((x,i)=>i>u && x.type==="function_call_output"))
  const edit=!!stage && scope.fieldUsers?.at(-1)?.startsWith?.("fields@")
  const fields=fieldState(input,scope,{includeCurrent:edit})
  if(fields.revision<0 || fields.fields.some(x=>!["site","units"].includes(x)))return fallback("fields")
  // The capture protocol has one result per completed user turn. An
  // incomplete transcript cannot establish the meaning of an ordinal.
  let calls=0,turn=0
  for(const item of input){
    if(item.type==="function_call_output")calls++
    if(item.role!=="user")continue
    const text=scope.fieldUsers[turn]
    const parts=item.content
    if(calls!==turn || !Array.isArray(parts) || parts.length!==1 ||
       parts[0]?.type!=="input_text" || parts[0].text!==text ||
       typeof text!=="string")return fallback("transcript")
    // fieldState already validated every historical fields@ command.
    if(turn<users.length-1 && !text.startsWith("fields@") &&
       !resolve(text,turn,input,stage,scope,trusted.ids))return fallback("standing")
    turn++
  }
  if(calls!==turn-1+stage)return fallback("transcript")
  if(edit && !history.length)return fallback("source")
  const current=edit?{indices:[],named:false}:resolve(scope.fieldUsers.at(-1),history.length,input,stage,scope,trusted.ids)
  if(!current)return fallback("task")
  if(!ordinary(input,stage,trusted.ids,scope.grants) || (!stage && !current.named))return fallback("source")
  const wanted=new Set(current.indices)
  if(fields.fields.length)wanted.add(1)
  const required=history.filter((_,i)=>wanted.has(i+1)).map(x=>x.call_id)
  const added=required.filter(id=>ids.includes(id))
  if(added.length>6)return fallback("limit")
  const packet=added.length?repairMany(added):compact
  const remaining=ids.filter(id=>!added.includes(id))
  const {name,args}=scope.grants[0]
  function retry(extra){
    if(binding!==scopeKey(scope) || binding!==trusted.key ||
       !scope.grants.some(g=>g.name===name && g.args===args) ||
       !raw.tools.some(t=>t.type==="function" && t.name===name) ||
       input.some(x=>x.type==="function_call_output" && !trusted.ids.has(x.call_id)))
      throw Error("Delivery denied")
    if(!Array.isArray(extra) || !extra.length || extra.length>2 ||
       new Set(extra).size!==extra.length || !extra.every(id=>remaining.includes(id)))
      throw Error("Retry denied")
    const all=[...added,...extra]
    return all.length>6?full:repairMany(all)
  }
  const replaced=compact.input.filter(x=>x.type==="function_call_output" && added.includes(x.call_id))
  return {why:edit?"edit":"known",packet,required,added,replaced,ids:remaining,retry}
}
// Auditor sends late test lists only after the first packet is fixed.
if(import.meta.main){
  const {createInterface}=await import("node:readline")
  const lines=createInterface({input:process.stdin})[Symbol.asyncIterator]()
  const send=value=>process.stdout.write(JSON.stringify(value)+"\n")
  for await(const line of lines){
    const {raw,grant,tags,session,delta,users}=JSON.parse(line)
    const scope={native:true,inline:true,ordered:delta==="ocr",delta,fieldUsers:users,
      sessionID:session,agent:"build",epoch:"fixture",managed:[grant.name],grants:[grant]}
    const start=performance.now()
    const result=plan(raw,scope,{key:scopeKey(scope),ids:new Set(tags)})
    send({...result,ms:performance.now()-start})
    if(result.ids.length){
      for(const group of JSON.parse((await lines.next()).value)){
        const begin=performance.now()
        const packet=result.retry(group)
        send({packet,ms:performance.now()-begin})
      }
    }
  }
}
