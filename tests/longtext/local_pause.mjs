// Isolated loopback probe. Only numeric policy state persists across CLI invocations.
import { attachPhase } from "./phase_host.mjs"
import { appendFileSync } from "node:fs"
import { createHash } from "node:crypto"
import { choose,tokens } from "./meter.mjs"
import { initial,decide,settle } from "./pause.mjs"

export async function attach(ctx,config){
  if(config.phase)return attachPhase(ctx,config)
  let turn
  const write=row=>appendFileSync(config.report,JSON.stringify(row)+"\n",{mode:0o600})
  const scopeId=(e,scope)=>createHash("sha256").update(JSON.stringify(
    [e.sessionID,e.agent,scope.epoch,scope.grants.map(g=>[g.name,g.args])])).digest("hex")
  await ctx.session.hook("http.response",async e=>{
    if(e.kind!=="primary" || !turn?.last)return
    const {last,key,state,first,slot}=turn
    const {views,d,url,scope,trusted,pick}=last
    turn=undefined
    if(e.request.url!==url || scopeId(e,scope)!==key || !e.response.ok)throw Error("Changed scope")
    let target=e.response.headers.get("x-lab-restore")
    const serial=config.policy==="serial"
    let current=pick.body,candidates=views
    const hops=[]
    let extra=0,control=0,denied=false,repeat=null
    while(target){
      const items=views[0].input
      const pos=items.findIndex(x=>x.type==="function_call_output" && x.call_id===target)
      const call=items[pos-1]
      denied=hops.length>=6 || !d.second || !trusted.has(target) || pos<1 || pos>=items.findLastIndex(p=>p.role==="user") ||
        call?.type!=="function_call" || call.call_id!==target || items[pos].output==="Snapshot unavailable" ||
        items[pos].output===current.input[pos].output ||
        !scope.grants.some(g=>g.name===call.name && g.args===call.arguments)
      if(!denied){
        // Recheck ALL resources whose accepted history could reappear, including current output.
        for(const g of scope.grants){
          const a=JSON.parse(g.args)
          const resource=a.path??a.file_path??a.uri??a.url
          try{
            for(const r of ["*",resource])
              await ctx.permission.assert({sessionID:e.sessionID,agent:e.agent,action:g.name,resources:[r]})
          } catch(error){
            if(error?.name!=="Tool.Error" && error?._tag!=="Tool.Error")throw error
            denied=true
            break
          }
        }
      }
      if(denied)break
      const fee=tokens(JSON.stringify({restore:target}))
      if(fee>32)throw Error("Selector over budget")
      control+=fee
      const start=performance.now()
      candidates=candidates.map(v=>({...v,input:v.input.with(pos,items[pos])}))
      const retry=config.policy==="rapid"?choose([views[0]]):choose(candidates)
      repeat=retry.index
      current=retry.body
      const cost=retry.costs[repeat]+fee+tokens("OK")
      extra+=cost
      hops.push({target,cost,ms:performance.now()-start})
      const response=await fetch(url,{method:"POST",redirect:"error",
        headers:{"Content-Type":"application/json"},body:JSON.stringify(current)})
      if(!response.ok || (!serial && response.headers.has("x-lab-restore")))throw Error("Unexpected replay")
      e.response=response
      if(!serial)break
      config.afterReplay?.()
      target=response.headers.get("x-lab-restore")
    }
    const next=denied?initial():settle(state,d,extra)
    if(config.policy==="rapid" && next.wait>1)next.wait=1
    await ctx.storage.set(slot,next)
    const blockedControl=denied?tokens(JSON.stringify({restore:target})):0
    write({state,next,first,d,extra,control,denied,repeat,target,hops,blockedControl})
  },{providerID:"openai"})
  return async (e,scope,trusted,views)=>{
    const key=scopeId(e,scope)
    const slot="pause:"+key
    const start=performance.now()
    const pick=choose(views)
    const ms=performance.now()-start
    let index=pick.index
    if(!turn){
      const state=await ctx.storage.get(slot)??initial()
      if(config.policy==="pause" && state.wait)index=0
      turn={slot,key,state,first:pick.costs[0]-pick.costs[index]}
    }else{
      if(turn.last)throw Error("Unexpected third primary")
      // Grants changed between primary requests. Do not borrow any credit.
      if(key!==turn.key)turn={key,slot,state:initial(),first:0}
      const policy=config.policy==="serial"?"always":config.policy==="rapid" || config.policy==="first"?"reserve":config.policy
      const d=decide(turn.state,pick.costs[0],turn.first,config.policy==="first"?0:pick.gain,policy)
      if(!d.second)index=0
      turn.last={views,d,url:e.request.url,scope,trusted,pick}
    }
    write({costs:pick.costs,index,ms})
    return views[index]
  }
}
