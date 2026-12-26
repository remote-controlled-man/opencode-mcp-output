// Only an estimate of whether history is useful. Never a permission check.
export function infer(text,input,i,trusted){
  const u=input.findLastIndex(x=>x.role==="user")
  const pos=input.findLastIndex((x,k)=>x.type==="function_call_output" && (i?k>u:k<u))
  const result=input[pos],call=input[pos-1]
  if(u<0 || call?.type!=="function_call" || result?.type!=="function_call_output" ||
    call.call_id!==result.call_id || !trusted.has(call.call_id) || result.output==="Snapshot unavailable" ||
    !["fetch_fetch","vision_ocr_image","files_read_text_file"].includes(call.name))return "unsupported"
  if(typeof text!=="string")return "unknown"
  if(/历史|原文|逐字|上次|引用|对比|比较|\b(history|previous|verbatim|quote|compare|original)\b/iu.test(text)){
    const before=/选工具前|调用前|before (?:choosing|calling)/iu.test(text)
    const after=/回答时|执行后|when answering|after reading/iu.test(text)
    if(before===after || (i?after:before))return "original"
  }
  if(!/当前|最新|本次|\b(current|latest|today)\b/iu.test(text))return "unknown"
  if(i){
    let a
    try { a=JSON.parse(call.arguments) }catch{return "unsupported"}
    if(!a || typeof a!=="object" || Array.isArray(a))return "unsupported"
    if((call.name==="fetch_fetch" && a.raw===true) ||
       (call.name==="vision_ocr_image" && a.language_correction===false))return "parameter"
  }
  return "eligible"
}

// Count only completed first-stage decisions toward the cooldown. Skips
// never signal success. A paid retry at either stage affects the same job.
export function decide(s,i,cue,full,gain,extended=false){
  if(s.misses>=(extended?3:2))return "stop"
  if(s.retry && (i || s.cool>0))return "pause"
  if(cue!=="eligible")return cue
  if(!gain)return "plain"
  if(!s.retry)return "eligible"
  return (extended && s.misses===2?8:12)*gain>=full?"probe":"price"
}

export function feedback(s,i,reason,fee,extended=false){
  if(fee){
    s.misses=(s.misses??0)+1
    s.cool=extended && s.misses===2?4:2
    s.retry=true
  }else if(reason==="probe"){
    s.retry=false
  }else if(i===0 && s.cool>0)s.cool--
}
