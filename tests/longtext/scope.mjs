// A closed set of current-field requests. Do not search for a keyword in a clause.
const zh=/^(?:请)?(?:只需|仅需|只要|仅|只)?(?:给出|读取|输出|提取|列出|返回|显示|提供|报告|写出|报)?(?:当前|最新|本次)(?:的)?(?:文档|文件|记录|公告|通知|报告|页面|版本)?(?:的)?(?:编号|号码|登记号|识别码|数值|标题|代码)(?:即可)?[。.!！]?$/u
const en=/^(?:please )?(?:(?:extract|give|show|read|print|report|return|list|display|provide) )?(?:only )?(?:the )?(?:current|latest|today's) (?:(?:document|page|report|record|bulletin|notice|file|edition)(?:'s)? (?:(?:and )?(?:return|give|report) (?:the |its )?)?)?(?:id|code|number|value|heading|title|identifier)(?: only)?[.!]?$/u

export function direct(text){
  if(typeof text!=="string" || text.length>160)return false
  const s=text.normalize("NFKC").trim().toLowerCase().replaceAll("’","'").replace(/[ \t]+/gu," ")
  return zh.test(s) || en.test(s)
}

const persistent=/从现在起|从此|后续|以后|今后|接下来|接着每|每(?:次|次都|一?轮|一?问)|一直|始终|默认|全程|本会话|全会话|\b(?:always|henceforth|from (?:here|now) on|going forward|for (?:all|every|the rest)|each (?:time|turn|request)|every (?:time|turn|request)|by default|throughout|until (?:i|further))\b/iu

export function standing(input){
  const user=input.findLastIndex(p=>p.role==="user")
  if(user<0)return true
  return input.slice(0,user).some(p=>p.role==="user" &&
    (Array.isArray(p.content)?p.content:[p.content]).some(v=>
      persistent.test(String(v?.text??v??"").normalize("NFKC"))))
}

// Before selection only the last two completed calls are visible. After selection
// use the actual current call. A grant match never replaces live authorization.
export function ordinary(input,stage,trusted,grants){
  const u=input.findLastIndex(p=>p.role==="user")
  if(u<0)return false
  let prev
  for(let k=stage?input.length-1:u-1;k>(stage?u:0);k--){
    const v=input[k]
    if(v.type!=="function_call_output")continue
    const c=input[k-1]
    if(c?.type!=="function_call" || !trusted.has(c.call_id) || c.call_id!==v.call_id ||
       v.output==="Snapshot unavailable" ||
       !grants.some(g=>g.name===c.name && g.args===c.arguments))return false
    if(prev)return prev.name===c.name && prev.arguments===c.arguments
    let a
    try{a=JSON.parse(c.arguments)}catch{return false}
    if(!a || typeof a!=="object" || Array.isArray(a))return false
    const keys=Object.keys(a).length
    const path=typeof a.path==="string" && a.path.length>0
    const ok=c.name==="files_read_text_file"?keys===1 && path:
      c.name==="fetch_fetch"?keys===1 && typeof a.url==="string" && a.url.length>0:
      c.name==="vision_ocr_image" && keys===2 && path && Array.isArray(a.languages) &&
        a.languages.length===1 && a.languages[0]==="en-US"
    if(!ok)return false
    if(stage)return true
    prev=c
  }
  return !!prev
}
