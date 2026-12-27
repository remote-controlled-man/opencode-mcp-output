// Only the disposable two-request OpenCode benchmark installs this hook.
import { appendFileSync } from "node:fs"
import { createHash } from "node:crypto"
import { choose,tokens,measure } from "./meter.mjs"
import { evidence as sourceEvidence,accepts } from "./source.mjs"
import { fieldState,currentTask } from "./fields.mjs"
import { obligations } from "./terms.mjs"
import { direct,standing,ordinary } from "./scope.mjs"
import { cappedPlan,cappedSettle,splitPlan,splitSettle } from "./split.mjs"
import { confidence,budget,observe } from "./confidence.mjs"
import { normalize } from "./local_cues.mjs"
import { infer,decide,feedback } from "./intent.mjs"
import { fresh,plan,settle } from "./phase.mjs"

const slot=(e,s)=>"stage:"+createHash("sha256").update(JSON.stringify(
  [e.sessionID,e.agent,s.epoch,s.grants.map(g=>[g.name,g.args])])).digest("hex")

// Price markers in the entire repeated history. Keep the wire text untouched.
function declarationCost(full,original){
  let changed=false
  const input=full.input.map(p=>{
    if(p.role!=="user" || !Array.isArray(p.content))return p
    const part=p.content.at(-1)
    if(typeof part?.text!=="string")return p
    const text=part.text.replace(/^history=(none|required)\n/u,"")
    if(text===part.text)return p
    changed=true
    return {...p,content:p.content.with(-1,{...part,text})}
  })
  return changed?original-measure({...full,input}):0
}

function historical(t,id){
  const a=t.full.input
  const i=a.findIndex(x=>x.type==="function_call_output" && x.call_id===id)
  const call=a[i-1]
  return t.d.share && i>=1 && i<a.findLastIndex(x=>x.role==="user") &&
    t.trusted.has(id) && call.type==="function_call" && call.call_id===id &&
    a[i].output!=="Snapshot unavailable" && a[i].output!==t.sent.input[i].output &&
    t.scope.grants.some(g=>g.name===call.name && g.args===call.arguments)
}

async function allowed(ctx,e,scope){
  for(const g of scope.grants){
    const a=JSON.parse(g.args)
    const resource=a.path??a.file_path??a.uri??a.url
    if(!resource)return false
    try{
      for(const r of ["*",resource])
        await ctx.permission.assert({sessionID:e.sessionID,agent:e.agent,action:g.name,resources:[r]})
    }catch(err){
      if(err?.name==="Tool.Error" || err?._tag==="Tool.Error")return false
      throw err
    }
  }
  return true
}

function matches(t,e,scope,stage,version){
  return t && t.sessionID===e.sessionID && t.agent===e.agent &&
    typeof scope.message==="string" && scope.message.length>0 && t.message===scope.message &&
    t.stage===stage && Number.isSafeInteger(version) && version>=0 &&
    version===scope.generation && t.generation===version &&
    typeof t.job==="string" && t.job.length>0 && t.job.length<=64
}

export async function attachPhase(ctx,config){
  const intent=config.policy==="intent"
  const owned=intent && !!config.lease
  const risk=owned && config.risk===true
  const split=risk && config.split===true
  const scoped=split && config.scoped===true
  const source=scoped && config.source===true
  const terms=source && config.terms===true
  const recovery=terms && config.recovery===true
  const independent=recovery && config.independent===true
  const capped=config.capped===true
  if(capped && !independent)throw Error("A bound sender is required")
  const local=Object.hasOwn(config,"localTask")
  if(local && !capped)throw Error("Local declarations require a capped sender")
  // Each standalone CLI invocation owns exactly one prompt and both stages.
  let prompt
  if(local)await ctx.session.hook("prompt",async e=>{
    prompt=prompt===undefined?{session:e.sessionID,id:e.messageID}:null
  })
  let pending,first
  await ctx.session.hook("http.response",async e=>{
    if(e.kind!=="primary" || !pending)return
    const t=pending
    if(t.loading || t.responding)throw Error("Concurrent response")
    if(e.request.url!==t.url || slot(e,t.scope)!==t.key || !e.response.ok)
      throw Error("Phase mismatch")
    t.responding=true
    const id=e.response.headers.get("x-lab-restore")
    const control=id?tokens(JSON.stringify({restore:id})):0
    let denied=false,extra=0
    if(id){
      if(control>32)throw Error("Oversize selector")
      const body=JSON.stringify(t.full)
      config.beginRetry?.()
      denied=!historical(t,id) || !await allowed(ctx,e,t.scope)
      // A second live pass can catch changes between resources. This is
      // not an atomic grant. Keep unversioned trials on loopback only.
      if(intent)denied ||= !await allowed(ctx,e,{grants:[...t.scope.grants].reverse()})
      else denied ||= !Number.isSafeInteger(t.version) || t.version!==config.revision?.()
      if(!denied){
        const response=await fetch(t.url,{method:"POST",redirect:"error",
          headers:{"Content-Type":"application/json",...(owned?{"X-Lab-Lease":config.lease}:{})},body})
        if(!response.ok || response.headers.has("x-lab-restore"))throw Error("Replay failed")
        e.response=response
        extra=t.costs[0]+control+tokens("OK")
      }
    }
    if(denied && capped){
      const {seed,toll}=t.d
      t.state={...fresh(),seed,misses:t.state.misses??0,credit:Math.min(0,t.state.credit)-toll-control}
      if(t.d.i===0 && t.d.share)t.state.front=true
    }
    else if(denied)t.state=config.policy==="signal" && t.state.veto?{...fresh(),veto:true}:fresh()
    else settle(t.state,t.d,extra)
    if(capped && !denied)cappedSettle(t.state,t.d,extra)
    else if(split && !denied)splitSettle(t.state,t.d,extra)
    else if(risk && !denied)observe(t.state,t.d.i,t.d.reason,extra,t.costs[0],t.d.gain)
    else if(intent && !denied)feedback(t.state,t.d.i,t.d.reason,extra,owned)
    if(extra && config.policy==="signal")t.state.veto=true
    await ctx.storage.set(t.slot,t.state)
    const {d,costs,index,ms,state}=t
    appendFileSync(config.report,JSON.stringify({d,costs,index,ms,id,control,extra,denied,state})+"\n",{mode:0o600})
    first=d.i===0?{key:t.key,allow:d.share && !id}:undefined
    pending=undefined
  },{providerID:"openai"})
  return async(e,scope,trusted,views)=>{
    if(pending)throw Error("Concurrent phase")
    const key=slot(e,scope)
    const url=e.request.url
    const u=new URL(url)
    if(u.protocol!=="http:" || u.hostname!=="127.0.0.1" || u.pathname!=="/v1/responses")
      throw Error("Isolated loopback required")
    pending={loading:true}
    const version=config.revision?.()
    const start=performance.now()
    const stage=first?1:0
    const signal=config.policy==="signal"
    const ticket=signal?config.signal?.():null
    const valid=matches(ticket,e,scope,stage,version) && ["compact","original"].includes(ticket.history)
    const storageKey=capped?"capped:"+key:independent?"independent:"+key:recovery?"recovery:"+key:terms?"terms:"+key:source?"source:"+key:scoped?"scope:"+key:split?"split:"+key:risk?"risk:"+key:owned?"owned:"+key:intent?"intent:"+key:signal?JSON.stringify(["signal",key,version,valid?ticket.job:null]):key
    const state=await ctx.storage.get(storageKey)??fresh()
    const {costs,index:best,gain}=choose(views)
    let d
    if(intent){
      const bound=prompt?.session===e.sessionID && prompt?.id && prompt.id===scope.message
      const order=local && (!bound || !config.localTask)?null:config.localTask
      const {task,history}=independent?currentTask(views[0].input,scope,order):{task:scope.instruction}
      const prior=infer(task,views[0].input,stage,trusted)
      const cue=owned?infer(normalize(task,scope.previous),views[0].input,stage,trusted):prior
      const level=risk?confidence(cue,task):undefined
      if(split){
        const evidence=scoped?{
          taskOK:direct(task),standing:standing(views[0].input),
          argsOK:ordinary(views[0].input,stage,trusted,scope.grants)
        }:null
        if(source)Object.assign(evidence,sourceEvidence(task,views[0].input,stage,scope.grants,trusted))
        if(terms)Object.assign(evidence,obligations(views[0].input))
        if(recovery)Object.assign(evidence,fieldState(views[0].input,scope))
        if(independent)evidence.history=history
        const pass=terms?(!independent || history==="none") && !evidence.blocked && accepts({...evidence,standing:false,contract:evidence.held},stage) &&
          (stage===1 || evidence.source==="named"):
          source?accepts(evidence,stage):!scoped || evidence.taskOK && !evidence.standing && evidence.argsOK
        const approved=pass?level:"low"
        const decision=capped?
          cappedPlan(state,stage,approved,costs[0],gain,local?0:declarationCost(views[0],costs[0]),local?5:3):
          splitPlan(state,stage,approved,costs[0],gain,evidence?.released)
        d={...decision,cue,prior,level,...evidence}
      }
      else{
        const reason=risk?budget(state,stage,level,costs[0],gain):decide(state,stage,cue,costs[0],gain,owned)
        const use=reason==="eligible" || reason==="probe"
        d={...plan(state,stage,costs[0],use?gain:0,"forced"),cue,prior,reason,level}
      }
      if(!await allowed(ctx,e,{grants:[...scope.grants].reverse()}))
        throw Error("Grant changed before primary")
    }else d=signal?plan(state,stage,costs[0],valid && ticket.history==="compact" && !state.veto?gain:0,"forced"):
      plan(state,stage,costs[0],gain,config.policy,!first || (first.key===key && first.allow))
    if(signal)d.reason=!valid?"unavailable":ticket.history==="original"?"original":state.veto?"veto":"eligible"
    if((signal && scope.generation!==version) || version!==config.revision?.())throw Error("Grant changed before primary")
    const index=d.share?best:0
    const ms=performance.now()-start
    pending={key,slot:storageKey,url,scope,trusted,version,d,index,costs,ms,state,full:views[0],sent:views[index]}
    return views[index]
  }
}
