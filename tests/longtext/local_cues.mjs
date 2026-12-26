// Conservative, clause-local exceptions. Unknown clauses still use the old fallback.
export function normalize(text,previous){
  if(typeof text==="string" && /^(?:同样处理|按刚才的要求|照上次的要求做|再来一次|same again|do the same|repeat that|same as before)[.!。！]?$/iu.test(text.trim())){
    text=previous
  }
  if(typeof text!=="string")return text
  return text.toLowerCase().split(/[，。；,;.!?！？\n]|\bbut\b|但是|但/u).map(s=>{
    if(/(?:不必|无需|不用|不要|别|禁止|请勿|不需要)(?:再)?(?:引用|对比|比较|参照|查看|回看|提及|核对|使用|抄录|带上|复述|看)?(?:上次|历史|过去|旧版|原文|前一版|上一版|之前|旧记录)|\b(?:no (?:comparison|need to (?:quote|compare)|history|historical|previous|quotes?)|(?:do not|don't|never|without) (?:quote|quoting|compare|comparing|refer|mention|use|include|revisit))\b/u.test(s) &&
       !/还要|仍需|同时|仍要|并且|\band\b|\balso\b|\bstill\b/u.test(s)){
      return /当前|最新|本次|\b(current|latest|today)\b/u.test(s)?"current":""
    }
    return s.replace(/前一版|上[一次]版|旧版|那一条|那个版本|那份|先前|上一回|照抄|上条|\b(?:earlier|prior|preceding|that one|that version|yesterday|old|former|last time)\b/gu," history ")
  }).join(",")
}
