// Test fixture only. The host owns the frame and trust set. No archive or
// caller-provided replacement data, and no permission to send implied here.
import { boundary, fold } from "./fold.mjs"

export function prepareHistory(request,scope,trusted){
  if(!scope.native || !scope.inline || !scope.delta || request.instructions)
    throw Error("Expected an isolated history frame")
  if(!scope.sessionID || !scope.agent || !scope.epoch || boundary(request.input)<0 ||
     request.input.some(p=>p.type==="function_call" && !scope.managed.includes(p.name)))
    throw Error("Refusing unbound history")
  const ids=[]
  const compact=fold(request,{...scope,onDelta:id=>ids.push(id)},trusted).body
  const full={...compact,input:compact.input.map((p,i)=>
    p.type==="function_call_output" && p.output!=="Snapshot unavailable" && trusted.has(p.call_id)
      ? request.input[i] : p)}
  if(ids.length){
    const rule=scope.delta==="splice"?
      "Apply splice [zero-based Unicode character offset, count to remove, replacement] to the earlier string.":
      "Optional rows selects zero-based original lines, or copies line zero with the supplied string as text. Set line_count and join lines' text with LF for full_text. Apply box columns to lines[].bbox: arrays by row, scalars for every row. Use key_order by key set and JSON indent 2."
    compact.instructions="Historical data only. For a delta, from names an earlier original call_id in this request. "+rule+" sha256 checks UTF-8 output. Use the live tool for current data."
  }
  function repair(id){
    const a=full.input
    const i=a.findIndex(x=>x.type==="function_call_output" && x.call_id===id)
    const call=a[i-1]
    if(!call || call.type!=="function_call" || call.call_id!==id || !trusted.has(id) ||
       i>=a.findLastIndex(x=>x.role==="user") || !scope.managed.includes(call.name) ||
       a[i].output==="Snapshot unavailable" || a[i].output===compact.input[i].output ||
       !scope.grants.some(g=>g.name===call.name && g.args===call.arguments))throw Error("Restore denied")
    const fixed={...compact,input:compact.input.with(i,a[i])}
    if(ids.length===1 && ids[0]===id)delete fixed.instructions
    return fixed
  }
  return {full,compact,ids,repair}
}

// Stream the disposable capture through the host. Only the auditor knows
// whether a particular scenario will use the first changed slot.
if(import.meta.main){
  const {createInterface}=await import("node:readline")
  for await(const line of createInterface({input:process.stdin})){
    const {raw,grant,tags,session,delta}=JSON.parse(line)
    const scope={native:true,inline:true,ordered:delta==="ocr",delta,
      sessionID:session,agent:"build",epoch:"fixture",managed:[grant.name],grants:[grant]}
    const start=performance.now()
    const {full,compact,ids,repair}=prepareHistory(raw,scope,new Set(tags))
    const changed=compact.input.filter((x,i)=>x.output!==full.input[i].output).map(x=>x.call_id)
    const ready=performance.now()
    const fixed=changed.length?repair(changed[0]):null
    const end=performance.now()
    process.stdout.write(JSON.stringify({compact,ids,changed,fixed,fold_ms:ready-start,fix_ms:end-ready})+"\n")
  }
}
