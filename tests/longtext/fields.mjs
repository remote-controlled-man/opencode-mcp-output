// Rebuild from the ordered user history. A directive replaces the entire
// output list. It never grants access to a tool, snapshot or other session.
const command=/^fields@([1-9]\d{0,5}) = (-|[a-z][a-z0-9_]{0,31}(?:,[a-z][a-z0-9_]{0,31}){0,15})$/u
const marker=/fields\s*@/iu

export function fieldState(input,scope){
  const bad={revision:-1,fields:[],blocked:true,released:false}
  const users=input.filter(p=>p.role==="user")
  if(scope.compacted || !users.length || !Array.isArray(scope.fieldUsers))return bad
  const source=scope.fieldUsers
  if(users.length!==source.length)return bad
  let fields=[],revision=0
  for(let i=0;i<users.length-1;i++){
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
