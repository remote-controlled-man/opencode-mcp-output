// Only explicit field operations may remove dependencies. Unknown standing
// instructions can add a veto, never authorize an early call or clear a veto.
import { standing } from "./scope.mjs"
import { contract } from "./source.mjs"

const addZh=/^(?:每次|每条回复都|所有回答都|后续都)(?:请)?(?:附上|加上|带上)(?:首单|首页|第一条记录|初始记录|首张收据)的([\p{Script=Han}]{1,10})$/u
const addEn=/^(?:always|in every reply,?) (?:append|include) (?:the )?([a-z]+(?: [a-z]+){0,3}) from (?:the )?(?:first|initial|opening) (?:receipt|report|record|invoice)$/u
const changeZh=/^把附加字段([\p{Script=Han}]{1,10})改为([\p{Script=Han}]{1,10})$/u
const changeEn=/^(?:change|replace) (?:the )?extra field ([a-z]+(?: [a-z]+){0,3}) (?:to|with) ([a-z]+(?: [a-z]+){0,3})$/u
const dropZh=/^(?:取消|移除)附加字段([\p{Script=Han}]{1,10})$/u
const dropEn=/^(?:drop|remove|cancel) (?:the )?extra field ([a-z]+(?: [a-z]+){0,3})$/u
const clear=/^(?:取消所有附加字段|取消全部输出字段约定|移除全部附加字段|(?:drop|remove|cancel) all (?:extra fields|output field rules))$/u
const implicit=/附加字段|短答|收尾都|答复都|每条|每份|末尾都|随答|惯用|一并带|照旧|照例|回复时|回答时|\b(?:extra field|short answers?|end (?:with|in)|append|our format|per reply|all answers|replies include|each response|as usual)\b/iu

export function obligations(input){
  const cutoff=input.findLastIndex(p=>p.role==="user")
  if(cutoff<0)return {held:true,ever:true}
  const fields=new Set()
  let unknown=false,ever=false
  for(const p of input.slice(0,cutoff)){
    if(p.role!=="user")continue
    const parts=Array.isArray(p.content)?p.content:[p.content]
    if(!parts.length || parts.some(v=>typeof (v?.text??v)!=="string")){
      unknown=ever=true
      continue
    }
    const s=parts.map(v=>v.text??v).join("\n").normalize("NFKC").trim().toLowerCase().replace(/[。.！!]$/u,"")
    const add=addZh.exec(s)??addEn.exec(s)
    const change=changeZh.exec(s)??changeEn.exec(s)
    const drop=dropZh.exec(s)??dropEn.exec(s)
    if(add)fields.add(add[1])
    else if(change){
      if(!fields.delete(change[1]))unknown=true
      fields.add(change[2])
    }else if(drop)fields.delete(drop[1])
    else if(clear.test(s))fields.clear()
    else{
      const prior=[p,{role:"user"}]
      if(!s || standing(prior) || contract(prior) || implicit.test(s) || /[。！？.!?]\s*\S/u.test(s))unknown=true
    }
    ever ||= unknown || fields.size>0
  }
  return {held:unknown || fields.size>0,ever}
}
