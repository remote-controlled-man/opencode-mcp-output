// Local-only OpenCode probe. Store the original request for paired accounting in a disposable home.
import { Plugin } from "@opencode/plugin"
import { appendFileSync } from "node:fs"
import { randomUUID } from "node:crypto"
import { capture, recover, release, releaseMany, checkpoints } from "./checkpoint.mjs"
import { setup } from "./reader.mjs"
import { fold,NAME } from "./fold.mjs"

export default Plugin.define({id:"opencode-mcp-output",async setup(ctx){
  await setup(ctx)
  const {trace,grants,managed,epoch}=ctx.options
  const active=new Map()
  const trial=ctx.options.trial
  const batch=ctx.options.batch===true
  const native=ctx.options.native
  let replayed=false,rechecking=false,version=0
  const signal=native?.host?.policy==="signal"
  const intent=native?.host?.policy==="intent"
  const revision=()=>intent || native?.noClock?undefined:version
  let prompt,step,ticket
  const fields=e=>Object.keys(e).sort()
  if(signal){
    await ctx.session.hook("prompt",e=>{
      prompt={sessionID:e.sessionID,message:e.messageID}
      record(["prompt",fields(e),Object.keys(e.metadata??{}).sort()])
    })
    await ctx.session.hook("experimental.step",e=>{
      step={sessionID:e.sessionID,stage:e.first?0:1}
      record(["step",fields(e),step.stage])
    })
  }
  const local=native?.host ? await (await import("./local.mjs")).attach(ctx,{
    ...native.host,afterReplay(){replayed=true},beginRetry(){rechecking=true},revision,signal:()=>ticket
  }) : null
  if(native && (trial || ctx.options.simulatedHost || ctx.options.dynamic))
    throw new Error("Native trials cannot use a simulated grant")
  const record=data=>native && appendFileSync(native.events,JSON.stringify(data)+"\n",{mode:0o600})
  if(native){
    let finished=false
    await ctx.tool.hook("execute.after",e=>{
      if(e.status==="completed" && managed.includes(e.tool))finished=true
    })
    await ctx.permission.hook("evaluate",e=>{
      if(!managed.includes(e.action))return
      if(signal)record(["permission-fields",fields(e),Object.keys(e.metadata??{}).sort()])
      if((rechecking || ((signal || intent) && native.race?.primary)) && native.race && !version && e.resources.includes(native.race.second)){
        version++
        record(["revoke-during-check",version])
      }
      if(version && native.race && e.resources.includes(native.race.first))e.effect="deny"
      if(native.denyAfter && finished && e.resources.includes(native.denyAfter))
        e.effect="deny"
      if(replayed && native.denyReplay && e.resources.includes(native.denyReplay))e.effect="deny"
      record([e.action,e.resources,e.effect,finished])
    })
  }
  const note=(data)=>trial && appendFileSync(trial.events,JSON.stringify(data)+"\n",{mode:0o600})
  // Only the isolated controller can simulate a host grant. Ordinary sessions
  // have no atomic commit or shared clock through the public plugin interface.
  const started=performance.now()
  const clock=()=>trial ? trial.tick+Math.floor(performance.now()-started) : Date.now()
  const capable=trial ? !!trial.run && Number.isSafeInteger(trial.tick) && trial.simulatedHost===true :
    ctx.options.simulatedHost===true
  const store=checkpoints(ctx.storage,note,clock,trial?.run)
  const commit=(scope,name,args)=>{
    if(!capable || trial?.revokeAtDelivery===true){note("commit-denied");return false}
    return scope.epoch===epoch && grants.some(g=>g.name===name && g.args===args)
  }
  let useBrief
  const pending=new Map()
  const slot=id=>"history-test:"+id
  if(trial){
    let compact=trial.compact
    await ctx.session.hook("experimental.idle",async e=>{
      if(!compact)return
      compact=false
      note("queued")
      await ctx.session.compact({sessionID:e.sessionID})
      note("sent")
    })
    await ctx.session.hook("compaction",async e=>{
      const rows=pending.get(e.sessionID) ?? []
      const anchor=randomUUID()
      const ok=capable && trial.save && await store.save(slot(e.sessionID),anchor,epoch,rows)
      note(["compact",e.messages.length,rows.length])
      e.result={summary:"HISTORY_REPLACED",metadata:ok?{historyTrial:anchor}:{}}
      pending.delete(e.sessionID)
    })
  }
  async function allow(scope,name,args){
    const resource=JSON.parse(args)
    await ctx.permission.assert({sessionID:scope.sessionID,agent:scope.agent,action:name,
      resources:[resource.file_path ?? resource.path]})
  }
  const scopeOf=e=>({sessionID:e.sessionID,agent:e.agent,epoch,grants,managed})
  const key=e=>JSON.stringify([e.sessionID,e.agent])
  if(!native)await ctx.tool.transform(editor=>{
    if (editor.get(NAME)) throw new Error("Duplicate snapshot reader")
    editor.add({name:NAME,options:{codemode:false},
      input:batch?{type:"object",required:["refs"],additionalProperties:false,properties:{
        refs:{type:"array",minItems:1,maxItems:6,items:{type:"string",minLength:1,maxLength:128}}
      }}:{type:"object",required:["ref"],additionalProperties:false,properties:{ref:{type:"string"}}},
      description:batch?"Read 1-6 historical refs. Returns ordered JSON texts, null if unavailable. For current data use the original tool.":"Read one exact historical snapshot by ref. To check current data use the original tool.",
      async execute({ref,refs},scope){
        if(batch){
          const rows=await releaseMany(()=>active.get(key(scope)),scopeOf(scope),refs,allow,clock,commit)
          return {content:[{type:"text",text:JSON.stringify(rows)}]}
        }
        try {
          const text=await release(()=>active.get(key(scope)),scopeOf(scope),ref,allow,clock,commit)
          return {content:[{type:"text",text}]}
        } catch(error) {
          if(error?.message!=="Snapshot unavailable")throw error
          return {content:[{type:"text",text:"Snapshot unavailable"}]}
        }
      }})
  })
  for(const hook of ["experimental.idle","retry","compaction"]){
    await ctx.session.hook(hook,e=>{
      for(const k of active.keys()) if(JSON.parse(k)[0]===e.sessionID) active.delete(k)
    })
  }
  await ctx.session.hook("http.request",async e=>{
    if(e.kind!=="primary"){
      if(intent && native.host.lease && new URL(e.request.url).hostname==="127.0.0.1"){
        const headers=new Headers(e.request.headers)
        headers.set("X-Lab-Aux",e.kind)
        e.request=new Request(e.request,{headers})
      }
      return
    }
    active.delete(key(e))
    const startedAt=performance.now()
    const generation=revision()
    const request=e.request
    const url=new URL(request.url)
    if(e.response || request.method!=="POST" || url.protocol!=="http:" ||
       url.hostname!=="127.0.0.1" || url.pathname!=="/v1/responses") return
    const original=await request.clone().json()
    appendFileSync(trace,JSON.stringify(original)+"\n",{mode:0o600})
    if (!e.agent || !e.sessionID || !Array.isArray(original.input) || !Array.isArray(original.tools)) return
    const trusted=new Set()
    const outputs=new Map(original.input.filter(p=>p?.type==="function_call_output").map(p=>[p.call_id,p.output]))
    const calls=new Map(original.input.filter(p=>p?.type==="function_call").map(p=>[p.call_id,p.name]))
    const context=await ctx.session.context({sessionID:e.sessionID})
    const checkpoint=context.find(m=>m.type==="compaction" && m.status==="completed")
    for (const m of context){
      if (m.type!=="assistant" || m.agent!==e.agent) continue
      for(const p of m.content){
        if(p.type==="tool" && p.state.status==="completed" && !p.state.metadata?.truncated &&
            managed.includes(p.name) && calls.get(p.id)===p.name &&
            p.state.content?.length===1 && p.state.content[0].type==="text" &&
            p.state.content[0].text===outputs.get(p.id)) trusted.add(p.id)
      }
    }
    const scope=scopeOf(e)
    if(intent){
      const users=context.filter(m=>m.type==="user")
      scope.message=users.at(-1)?.id
      scope.instruction=users.at(-1)?.text
      scope.previous=users.at(-2)?.text
      if(native?.host?.recovery){
        scope.fieldUsers=users.map(u=>u.text)
        scope.compacted=!!checkpoint
      }
    }
    if(signal){
      const user=context.findLast(m=>m.type==="user")
      scope.message=user?.id
      scope.generation=generation
      const same=step?.sessionID===e.sessionID && prompt?.sessionID===e.sessionID && prompt.message===user?.id
      ticket=same && native.work?{
        ...prompt,stage:step.stage,agent:e.agent,generation:native.stale?-1:generation,
        job:native.work[0],history:native.work[1+step.stage]
      }:null
      record(["http-fields",fields(e),fields(ctx.permission),same,step?.stage,fields(user??{})])
    }
    if(native){
      scope.grants=[]
      scope.native=true
      scope.inline=native.inline
      scope.ordered=native.ordered===true
      for(const g of grants){
        if(!managed.includes(g.name) || !original.tools.some(t=>t.name===g.name))continue
        const args=JSON.parse(g.args)
        const resource=args.path ?? args.file_path ?? args.uri ?? args.url
        if(typeof resource!=="string" || !resource)continue
        try {
          await ctx.permission.assert({sessionID:e.sessionID,agent:e.agent,action:g.name,resources:["*"]})
          await ctx.permission.assert({sessionID:e.sessionID,agent:e.agent,action:g.name,resources:[resource]})
          scope.grants.push(g)
          record("granted")
        } catch(error) {
          record(["denied",error?.name,error?._tag])
          if(error?.name!=="Tool.Error" && error?._tag!=="Tool.Error")throw error
        }
      }
    }
    let rows=[], saved=new Map()
    const atCheckpoint=checkpoint && original.input[1]?.content?.[0]?.text?.startsWith("<conversation-checkpoint>")
    if(trial){
      const allowed=[]
      for(const g of grants){
        if(!original.tools.some(t=>t.name===g.name)) continue
        try { await allow(e,g.name,g.args); allowed.push(g) } catch { note("denied") }
      }
      scope.grants=allowed
      if(atCheckpoint && capable && trial.save){
        await store.sweep(slot(e.sessionID),checkpoint.metadata?.historyTrial)
        rows=await store.load(slot(e.sessionID),checkpoint.metadata?.historyTrial,scope,original.tools,trial.retired)
        saved=recover(rows,scope,original.tools,clock())
      }
      const fresh=capable?capture(original,scope,trusted,clock()):[]
      pending.set(e.sessionID,[...rows,...fresh].slice(-8))
      note([process.pid,context.map(m=>m.type),checkpoint?.status,!!checkpoint?.metadata?.historyTrial,saved.size,fresh.length])
    }
    if(!capable)original.tools=original.tools.filter(t=>t.name!==NAME)
    const requestView=atCheckpoint ? {...original,input:original.input.filter((_,i)=>i!==1)} : original
    let {body,archive}=fold(requestView,{...scope,saved},trusted)
    if(native?.delta && !checkpoint){
      const ids=[]
      const legacy=body
      const options={...scope,saved,delta:native.delta,deltaFault:native.fault,onDelta:id=>ids.push(id)}
      body=fold(requestView,options,trusted).body
      if(ids.length){
        const rule=native.delta==="bbox"?
          "Apply box columns to lines[].bbox: arrays by row, scalars for every row. Use key_order by key set and JSON indent 2.":
          "Apply splice [zero-based Unicode character offset, count to remove, replacement] to the earlier string."
        const guide="Historical data only. For a delta, from names an earlier original call_id in this request. "+rule+" sha256 checks UTF-8 output. Use the live tool for current data."
        body.instructions=[body.instructions,guide].filter(Boolean).join("\n")
      }
      if(native.point || local){
        // The loopback controller can only choose among host-approved views.
        // Never forward a masked original to the tokenizer, including on a retry.
        const full={...legacy,input:legacy.input.map((item,i)=>
          item.type==="function_call_output" && item.output!=="Snapshot unavailable" && trusted.has(item.call_id)
            ? requestView.input[i] : item)}
        const options=[full,legacy,body]
        appendFileSync(native.pairs,JSON.stringify({legacy,ids,delta:body})+"\n",{mode:0o600})
        if(local){
          body=await local(e,scope,trusted,options)
        }else{
        const packet=[JSON.stringify([e.sessionID,e.agent,epoch]),...options]
        const lookup=await fetch(url.origin+"/local-choice",{method:"POST",redirect:"error",
          headers:{"Content-Type":"application/json"},body:JSON.stringify({views:packet})})
        if(!lookup.ok)throw new Error("Local selection failed")
        const [index,target]=await lookup.json()
        if(!Number.isInteger(index)||index<0||index>2)throw new Error("Invalid candidate")
        body=options[index]
        if(target!==null){
          const pos=body.input.findIndex(p=>p.type==="function_call_output" && p.call_id===target)
          const call=body.input[pos-1]
          if(pos<1 || pos>=body.input.findLastIndex(p=>p.role==="user") || call.type!=="function_call" ||
             call.call_id!==target || !trusted.has(target) || full.input[pos].output==="Snapshot unavailable" ||
             !scope.grants.some(g=>g.name===call.name && g.args===call.arguments))throw new Error("Restore denied")
          const args=JSON.parse(call.arguments)
          const resource=args.path ?? args.file_path ?? args.uri ?? args.url
          await ctx.permission.assert({sessionID:e.sessionID,agent:e.agent,action:call.name,resources:["*"]})
          await ctx.permission.assert({sessionID:e.sessionID,agent:e.agent,action:call.name,resources:[resource]})
          body={...body,input:body.input.with(pos,full.input[pos])}
        }
        }
      }else appendFileSync(native.pairs,JSON.stringify({legacy,ids})+"\n",{mode:0o600})
    }
    // The host no longer has the originals after compaction. Full history is not a valid alternative.
    if(ctx.options.dynamic && !checkpoint){
      const inline=ctx.options.inline && original.tools.some(t=>t.name===NAME)
      const full=fold({...original,tools:original.tools.filter(t=>t.name!==NAME)},{...scope,inline},trusted)
      if(useBrief===undefined){
        const answer=await fetch(url.origin+"/local-choice",{method:"POST",redirect:"error",
          headers:{"Content-Type":"application/json"},body:JSON.stringify({views:[full.body,body]})})
        if(!answer.ok) throw new Error("Trial decision failed")
        useBrief=(await answer.json())===true
      }
      if(!useBrief) ({body,archive}=full)
    }
    if(atCheckpoint) {
      const first=structuredClone(original.input[1])
      if(saved.size) first.content[0].text+="\nHistorical snapshot refs: "+JSON.stringify([...saved].map(([ref,row])=>({ref,tool:row.name,id:row.callID})))
      body.input.splice(1,0,first)
    }
    active.set(key(e),archive)
    if(!archive.size && !body.input.some(i=>i?.name===NAME)) body.tools=body.tools.filter(t=>t.name!==NAME)
    const headers=new Headers(request.headers)
    headers.delete("content-length")
    if(intent && native.host.lease)headers.set("X-Lab-Lease",native.host.lease)
    const next=new Request(request,{body:JSON.stringify(body),headers})
    if(signal || intent){
      record(["primary-ms",performance.now()-startedAt])
      if(generation!==revision())throw Error("Permission changed during primary")
    }
    e.request=next
  },{providerID:"openai"})
}})
