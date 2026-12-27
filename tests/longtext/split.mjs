// Research-only policy. Counters are local to one authorized history.
import { plan } from "./phase.mjs"

export function splitPlan(s,i,level,full,gain,released=false){
  const risk=full+33-gain
  const available=s.misses?s.reserve:(s.seed??(full+33))+s.credit
  // A release can move existing retry cover forward, never mint a new seed.
  const advance=released && s.seed && !s.misses && gain*8>=full ?
    Math.min(2*s.seed,Math.max(0,risk-available)):0
  let reason
  if(!gain)reason="plain"
  else if(s.misses>=3)reason="stop"
  else if(s.retry && (i || s.cool>0))reason="pause"
  else if(level!=="high")reason="uncertain"
  else if(s.retry && 8*gain<full)reason="price"
  else if(risk>available+advance)reason="cover"
  else reason=s.retry?"probe":"eligible"
  const use=reason==="probe" || reason==="eligible"
  return {...plan(s,i,full,use?gain:0,"forced"),reason,advance:use?advance:0}
}

// settle() has already booked gain minus fee in the actual net balance.
// Only the loss beyond the initial allowance reduces retry capacity.
export function splitSettle(s,d,fee){
  if(d.share){
    s.seed??=d.bound
    if(s.misses)s.reserve+=d.gain-fee
    else if(fee)s.reserve=2*s.seed+Math.max(0,s.credit)-Math.max(0,-s.credit-s.seed)
    if(s.reserve<0 || s.credit< -3*s.seed)throw Error("Split budget exceeded")
  }
  if(fee){
    s.misses=(s.misses??0)+1
    s.cool=Math.max(2,Math.min(8,Math.ceil((fee-d.gain)/d.gain)))
    s.retry=true
  }else if(d.reason==="probe")s.retry=false
  else if(d.i===0 && s.cool>0)s.cool--
}

// The initial request fixes one risk allowance per authorized history.
// Once a restore is paid, only actual savings may cover another one.
export function cappedPlan(s,i,level,full,gain,toll=0,multiple=3){
  if(![3,5].includes(multiple))throw Error("Invalid first allowance")
  if(!Number.isSafeInteger(toll) || toll<0 || toll>full)throw Error("Invalid declaration cost")
  const seed=s.seed??(full-toll+33)
  const cap=Math.min(Math.floor(32768*multiple/3),multiple*seed)
  const risk=full+33-gain+toll
  const funded=s.credit>=risk
  let reason="eligible"
  if(!gain)reason="plain"
  else if(level!=="high")reason="uncertain"
  else if(!funded && (s.misses || (i===1 && s.front) || risk>cap+Math.min(0,s.credit)))reason="cover"
  const d=plan(s,i,full,reason==="eligible"?gain:0,"forced")
  return {...d,reason,seed,cap,toll,advance:0}
}

export function cappedSettle(s,d,fee){
  s.front=d.i===0 && d.share
  s.seed=d.seed
  s.credit-=d.toll
  if(fee)s.misses=(s.misses??0)+1
  if(fee && s.credit < -d.cap)throw Error("Uncovered restore")
}
