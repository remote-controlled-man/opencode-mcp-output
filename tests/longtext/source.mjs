// Local study only. Resource names are evidence, never credentials.
import { direct } from "./scope.mjs"

function label(grant){
  try{
    const a=JSON.parse(grant.args)
    const path=a.url?new URL(a.url).pathname:a.path
    return path.split("/").pop().replace(/\.[^.]+$/u,"")
  }catch{return null}
}

export function evidence(text,input,stage,grants,trusted){
  const raw=typeof text==="string"?text.trim():""
  const match=/^(?:[Ff]rom |来源[ ]*)([A-Za-z0-9_-]{1,64})[,，]\s*(.+)$/u.exec(raw)
  const task=match?match[2]:raw
  const u=input.findLastIndex(x=>x.role==="user")
  const k=input.findLastIndex((x,i)=>x.type==="function_call_output" && (stage?i>u:i<u))
  const call=input[k-1]
  let source="unknown"
  if(match){
    const choices=grants.filter(g=>label(g)===match[1])
    source=choices.length===1 && call?.name===choices[0].name && call.arguments===choices[0].args?"named":"mismatch"
  }
  if(!match && stage===0 && u>0 && call){
    let n=0
    for(let i=0;i<u;i++){
      const out=input[i]
      if(out.type!=="function_call_output")continue
      const prev=input[i-1]
      if(prev?.type!=="function_call" || !trusted.has(out.call_id) ||
          prev.call_id!==out.call_id || prev.name!==call.name ||
          prev.arguments!==call.arguments || out.output==="Snapshot unavailable"){
        n=0
        break
      }
      n++
    }
    if(n>=3)source="stable"
  }
  return {source,simple:direct(task),format:formatting(task),contract:contract(input)}
}

export function accepts(x,stage){
  return x.argsOK && !x.standing && !x.contract && (x.simple || x.format) && x.source!=="mismatch" && (stage===1 || x.source==="named" || x.source==="stable")
}

// Only strip complete, local formatting operations. The operand must itself
// be a single current-field request. Never strip a trailing condition.
const operations=[
  /^(?:please )?(?:put|place|wrap|enclose|convert|render|set|express|format|show|return|print|display|output|write) (.+?) (?:in|inside|between|as|to|with) (?:a |one |two )?(?:square brackets|parentheses|double quotes|asterisks|code block|monospace|lowercase|uppercase|lower case|upper case|plain text|json string|csv row|decimal|two decimal places)$/iu,
  /^(?:please )?(?:return|show|extract|get|give|give me|print) (?:only )?(?:the )?(?:(?:first|last|final) (?:one |two |three |[1-9] )?(?:digits?|characters?|words?)|length|word count|character count|letters) (?:of|in|from) (.+)$/iu,
  /^(?:please )?(?:uppercase|lowercase|drop leading zeros from|sum the digits in) (.+)$/iu,
  /^(?:Prefix|Suffix|prefix|suffix) (.+?) with [A-Z0-9_-]{1,6}$/u,
  /^(?:请)?(?:把|将|给|对|为|用)?(.+?)(?:单独)?(?:放进|放在|置于|加|用|转成|转换为|输出成|并转成|以|改成)(?:一对|一行|成)?(?:方括号|圆括号|双引号|星号|代码块|大写|小写|纯文本|等宽字体|十进制|CSV|JSON字符串)(?:里|之间|形式|表示)?$/iu,
  /^(?:请)?(?:把|将|给|为)?(.+?)加(?:前缀|后缀) ?[A-Z0-9_-]{1,6}$/u,
  /^(?:请)?(?:把|给我|取|提取|报出|只提取|返回|对|我需要)?(.+?)(?:中|里)?(?:的)?(?:长度|字数|字符数|首个字符|首个词|英文字母|取(?:末|前|后)[一二两三四五1-9]位|保留[一二两三四1-4]位小数|输出时去掉前导零|做一次数字求和)$/u,
  /^(?:请)?用(?:双引号|圆括号|方括号|JSON字符串)(?:包住|返回)(.+)$/iu
]

export function formatting(text){
  if(typeof text!=="string" || text.length>160)return false
  const s=text.normalize("NFKC").replaceAll("’","'").trim().replace(/[。.!！]$/u,"")
  return operations.some(op=>{
    const m=op.exec(s)
    return !!m && direct(m[1])
  })
}

const rule=/约定|惯例|通则|格式固定|固定格式|统一(?:在|用|输出|加)|一律|答复规则|输出规则|照此执行|往后|都要附|每份答|沿用.{0,12}(?:列|字段|签名|后缀)|\b(?:house rule|convention|standing (?:order|rule|instruction)|standard (?:format|practice)|format rule|all (?:future )?(?:answers|replies|responses)|every (?:answer|reply|response)|keep (?:adding|including|appending)|as a rule|unless told otherwise)\b/iu

export function contract(input){
  const u=input.findLastIndex(p=>p.role==="user")
  if(u<0)return true
  for(let i=0;i<u;i++){
    const p=input[i]
    if(p.role!=="user")continue
    const parts=Array.isArray(p.content)?p.content:[p.content]
    if(parts.some(v=>rule.test(String(v?.text??v??"").normalize("NFKC"))))return true
  }
  return false
}
