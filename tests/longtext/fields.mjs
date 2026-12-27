// Rebuild from the ordered user history. A directive replaces the entire
// output list. It never grants access to a tool, snapshot or other session.
const command=/^fields@([1-9]\d{0,5}) = (-|[a-z][a-z0-9_]{0,31}(?:,[a-z][a-z0-9_]{0,31}){0,15})$/u
const marker=/fields\s*@/iu

export function fieldState(input,scope,{includeCurrent=false}={}){
  const bad={revision:-1,fields:[],blocked:true,released:false}
  const users=input.filter(p=>p.role==="user")
  if(scope.compacted || !users.length || !Array.isArray(scope.fieldUsers))return bad
  const source=scope.fieldUsers
  if(users.length!==source.length)return bad
  let fields=[],revision=0
  for(let i=0;i<users.length-(includeCurrent?0:1);i++){
    const c=users[i].content
    const parts=Array.isArray(c)?c:[c]
    const text=parts.map(x=>x?.text??x).join("\n")
    if(!marker.test(text) && !marker.test(source[i]))continue
    const op=command.exec(text)
    if(!op || text!==source[i] || parts.length!==1 || !text ||
       Number(op[1])!==revision+1)return bad
    fields=op[2]==="-"?[]:op[2].split(",")
    if((revision===0 && !fields.length) || new Set(fields).size!==fields.length)return bad
    revision++
  }
  return {revision,fields,blocked:fields.length>0,released:revision>0 && fields.length===0}
}

// A one-question statement is never inherited from a prior answer or tool.
// Both copies must contain the same standalone prefix and one task line.
export function currentTask(input,scope,local){
  const part=input.findLast(p=>p.role==="user")?.content
  const value=Array.isArray(part)?part.length===1 && part[0]:part
  const text=typeof value==="string"?value:value?.type==="input_text" && value.text
  if(typeof text==="string" && text===scope.instruction && text===scope.fieldUsers?.at(-1)){
    if(local!==undefined){
      if(local?.turn===scope.fieldUsers.length && local.task===text &&
         !scope.compacted && !/[\r\n]/u.test(text) && ["none","required"].includes(local.history))
        return {history:local.history,task:text}
      return {history:"unknown",task:text}
    }
    const m=/^history=(none|required)\n([^\r\n]+)$/u.exec(text)
    if(m)return {history:m[1],task:m[2]}
  }
  return {history:"unknown",task:scope.instruction}
}
