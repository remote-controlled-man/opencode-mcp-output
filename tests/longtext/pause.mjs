// Experimental per-session accounting. No tool content or future events in state.
export const initial=()=>({credit:0,wait:0,strikes:0,recent:[]})
const natural=x=>Number.isSafeInteger(x) && x>=0

export function decide(s,full,first,second,policy="reserve"){
  if(![full,first,second].every(natural)||second>full||!["reserve","pause","always"].includes(policy))
    throw Error("Invalid observation")
  const waiting=policy!=="always" && s.wait>0
  // One additional approved prompt, plus at most 32 control tokens and one reply token.
  const cover=policy==="reserve" && s.credit+first+second<full+33
  let mode=s.strikes?"probe":"share"
  if(!second)mode="plain"
  else if(waiting)mode="cool"
  else if(cover)mode="cover"
  return {mode,first:waiting && policy==="pause"?0:first,
          second:mode==="probe"||mode==="share"?second:0,policy}
}

export function settle(s,d,extra){
  if(!natural(extra)||(!d.second && extra))throw Error("Invalid repair")
  const credit=s.credit+d.first+d.second-extra
  if(d.policy==="reserve" && credit<0)throw Error("Exceeded one-retry envelope")
  if(!d.second || d.policy==="always")
    return {...s,credit,wait:Math.max(0,s.wait-1)}
  const recent=[...s.recent,extra].slice(-4)
  // Average extra per exposed turn = observed hit frequency × mean paid retry.
  const expected=recent.reduce((a,b)=>a+b,0)/recent.length
  if(d.mode==="probe" && !extra)return {...initial(),credit,recent:[0]}
  if(expected>d.second){
    const strikes=Math.min(s.strikes+1,3)
    return {credit,recent,strikes,wait:2**strikes}
  }
  return {...initial(),credit,recent}
}
