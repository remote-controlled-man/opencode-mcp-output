// Ordinal evidence for omitting history. These labels never grant access.
export function confidence(cue,text){
  if(cue!=="eligible" || typeof text!=="string")return "low"
  const s=text.normalize("NFKC").toLowerCase().replaceAll("’","'")
  const neg=s.match(/不|没|无|别|禁止|勿|莫|免|忽略|跳过|略过|省略|漏掉|\b(?:no|not|never|without|skip|omit|ignore|unless|except|hardly|avoid)\b|n't\b/gu)??[]
  if(neg.length>1 || /但|却|仍|并非|除了|除非|\b(?:but|yet|still|except|unless|rather)\b/u.test(s))return "low"
  if(/那|它|其[中余]|前者|后者|上回|上条|当时|刚才|照旧|差[异别]|参照|同样|原样|\b(?:it|its|them|those|that|earlier|former|latter|before|last|other|same|again|then|baseline|change[s]?|differ\w*|just seen)\b/u.test(s))return "low"
  if(!/当前|最新|本次|\b(?:current|latest|today)\b/u.test(s))return "low"
  if(neg.length || /历史|昨天|以往|旧|之前|原文|\b(?:prior|past|old|previous|history|historical)\b/u.test(s))return "medium"
  return /编号|号码|登记号|识别码|数值|标题|代码|\b(?:id|code|number|value|heading|title|identifier)\b/u.test(s)?"high":"medium"
}

// Charge a full restore plus at most 32 selector tokens and a one-token reply.
// A clear first attempt can incur a loss. No more unsecured bets after a miss.
export function budget(s,i,level,full,gain){
  if(!gain)return "plain"
  if(s.retry && (i || s.cool>0))return "pause"
  if(level!=="high" && level!=="medium")return "uncertain"
  const exposure=full+33-gain
  if(level==="medium" && s.credit<2*exposure)return "cover"
  if(s.misses && s.credit<exposure)return "cover"
  return s.retry?"probe":"eligible"
}

export function observe(s,i,reason,fee,full,gain){
  if(fee){
    s.misses=(s.misses??0)+1
    s.retry=true
    // Settle the fee before calculating remaining coverage.
    s.cool=Math.min(4,Math.ceil(s.misses*(full+33-gain)/Math.max(1,s.credit)))
  }else if(reason==="probe"){
    s.retry=false
  }else if(!i && s.cool>0)s.cool--
}
