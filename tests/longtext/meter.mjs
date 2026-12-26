import { Tiktoken } from "js-tiktoken/lite"
import ranks from "js-tiktoken/ranks/o200k_base"
const enc=new Tiktoken(ranks)
const sorted=(_,x)=>x && typeof x==="object" && !Array.isArray(x)
  ?Object.fromEntries(Object.keys(x).sort().map(k=>[k,x[k]])):x
export const tokens=s=>enc.encode(s,[],[]).length
export const measure=v=>tokens(JSON.stringify([v.instructions??null,v.tools,v.input],sorted))
export function choose(views,target=null){
  const items=views[0].input
  let pos=-1
  if(target!==null){
    pos=items.findIndex(p=>p.type==="function_call_output" && p.call_id===target)
    if(pos<0 || pos>=items.findLastIndex(p=>p.role==="user") || items[pos].output==="Snapshot unavailable")
      throw Error("Restore denied")
  }
  const candidates=pos<0?views:views.map(v=>({...v,input:v.input.with(pos,items[pos])}))
  const costs=candidates.map(measure)
  const index=costs.indexOf(Math.min(...costs))
  return {index,costs,body:candidates[index],gain:costs[0]-costs[index]}
}
