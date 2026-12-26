import { initial,settle as record } from "./pause.mjs"

export const fresh=()=>({limit:0,credit:0,steps:[initial(),initial()]})

// The demand signal only arrives in the response, after this decision.
export function plan(s,i,full,gain,policy="phase",allow=true){
  if(![0,1].includes(i) || !["phase","strict","forced"].includes(policy) ||
      !Number.isSafeInteger(gain) || !Number.isSafeInteger(full) || gain<0 || gain>full)
    throw Error("Bad phase inputs")
  const step=s.steps[i]
  const limit=i===0 && gain && !s.limit && policy==="phase"?full+33:s.limit
  const available=s.credit+(i===0?limit:0)
  const mode=!gain?"plain":policy==="forced"?"share":!allow?"skip":
    step.wait?"cool":available+gain<full+33?"cover":step.strikes?"probe":"share"
  const share=mode==="share" || mode==="probe"
  return {i,limit,mode,share,gain:share?gain:0,bound:full+33,policy}
}

export function settle(s,d,extra){
  if(!Number.isSafeInteger(extra) || extra<0 || extra>d.bound || (!d.share && extra))
    throw Error("Unexpected cost")
  const balance=s.credit+d.gain-extra
  if(d.policy!=="forced" && balance < -d.limit)throw Error("Risk limit exceeded")
  s.steps[d.i]=record(s.steps[d.i],{mode:d.mode,policy:d.policy==="forced"?"always":"pause",
      first:0,second:d.gain},extra)
  s.credit=balance
  s.limit=d.limit
}
