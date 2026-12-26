// Research-only policy. Counters are local to one authorized history.
import { plan } from "./phase.mjs"

export function splitPlan(s,i,level,full,gain){
  const risk=full+33-gain
  const available=s.misses?s.reserve:(s.seed??(full+33))+s.credit
  let reason
  if(!gain)reason="plain"
  else if(s.misses>=3)reason="stop"
  else if(s.retry && (i || s.cool>0))reason="pause"
  else if(level!=="high")reason="uncertain"
  else if(s.retry && 8*gain<full)reason="price"
  else if(risk>available)reason="cover"
  else reason=s.retry?"probe":"eligible"
  const use=reason==="probe" || reason==="eligible"
  return {...plan(s,i,full,use?gain:0,"forced"),reason}
}

// settle() has already booked gain minus fee in the actual net balance.
// A negative first outcome is never erased or subtracted from the retry pool.
export function splitSettle(s,d,fee){
  if(d.share){
    s.seed??=d.bound
    if(s.misses)s.reserve+=d.gain-fee
    else if(fee)s.reserve=2*s.seed+Math.max(0,s.credit)
    if(s.reserve<0 || s.credit< -3*s.seed)throw Error("Split budget exceeded")
  }
  if(fee){
    s.misses=(s.misses??0)+1
    s.cool=Math.max(2,Math.min(8,Math.ceil((fee-d.gain)/d.gain)))
    s.retry=true
  }else if(d.reason==="probe")s.retry=false
  else if(d.i===0 && s.cool>0)s.cool--
}
