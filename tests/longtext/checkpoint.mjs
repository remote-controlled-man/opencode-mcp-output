// Test-only. Store only the last eight authorized synthetic texts at a host checkpoint.
import { randomUUID } from "node:crypto"
import { NAME, scopeKey, summary, resolve } from "./fold.mjs"

export const lifetime = 15 * 60 * 1000
const validText = value => typeof value==="string" && value.length>=1024 && Buffer.byteLength(value)<=64000
const permitted = (scope, tools, call) => scope.sessionID && scope.agent && scope.epoch &&
  scope.managed.includes(call.name) && tools.some(t=>t.type==="function" && t.name===call.name) &&
  scope.grants.some(g=>g.name===call.name && g.args===call.arguments)
const enabled = tools => tools.some(t=>t.type==="function" && t.name===NAME)

export function capture(request, scope, trusted, now) {
  const {input,tools}=request
  if (!enabled(tools)) return []
  const rows=[], seen=new Set()
  for(const [i,call] of input.entries()){
    if (call?.type!=="function_call") continue
    if (!call.call_id || seen.has(call.call_id)) return []
    seen.add(call.call_id)
    const result=input[i+1]
    if (call.status!=="completed" || result?.type!=="function_call_output" || call.call_id!==result.call_id ||
        !trusted.has(call.call_id) || !permitted(scope,tools,call) || !validText(result.output)) continue
    const text=result.output
    const ref=JSON.parse(summary(scopeKey(scope),call,text)).ref
    rows.push({ref,call,text,created:now})
  }
  return rows.slice(-8)
}

export function recover(rows, scope, tools, now) {
  const archive=new Map()
  if (!enabled(tools) || !Array.isArray(rows) || rows.length>8) return archive
  const key=scopeKey(scope)
  for (const row of rows){
    if (!row || !Number.isSafeInteger(row.created) || row.created>now || now-row.created>=lifetime ||
        !validText(row.text) || !row.call || !permitted(scope,tools,row.call)) continue
    const {ref,call,text}=row
    if (JSON.parse(summary(key,call,text)).ref!==ref) continue
    const output=JSON.stringify({snapshot:true,ref})
    archive.set(ref,{key,text,name:call.name,args:call.arguments,output,callID:call.call_id,created:row.created,expires:row.created+lifetime})
  }
  return archive
}

// A permission decision can be stale by the time the host resumes the caller.
export async function release(current, scope, ref, authorize, now=Date.now, commit) {
  const archive=current()
  const check=()=>{
    if (current()!==archive) throw new Error("Snapshot unavailable")
    return resolve(archive,scope,ref,now())
  }
  check()
  const row=archive.get(ref)
  await authorize(scope,row.name,row.args)
  check()
  await authorize(scope,row.name,row.args)
  // Only a trusted host at the point of release can supply this decision.
  // No asynchronous permission verdict is accepted here.
  if(commit?.(scope,row.name,row.args)!==true)throw new Error("Snapshot unavailable")
  return check()
}

// One queue per fixture instance. This does not lock other host processes.
// Shared incarnation is supplied only with a common monotonic host clock.
// Without a host continuity guarantee a new store cannot restore earlier rows.
export function checkpoints(io,note,clock=()=>Math.floor(performance.now()),incarnation=randomUUID()) {
  let tail=Promise.resolve()
  const quarantine=new Set()
  function enqueue(op){
    const next=tail.then(op)
    tail=next.catch(()=>{})
    return next
  }
  async function purge(slot){
    quarantine.add(slot)
    try { await io.remove(slot) }
    catch {
      try { await io.set(slot,{rows:[]}) }
      catch { note("cleanup-failed"); return [] }
    }
    quarantine.delete(slot)
    return []
  }
  return {
    // Never delete the current key or guess whether a different host is alive.
    sweep:(session,active)=>enqueue(async()=>{
      if(!active || !session || !io.scan)return
      const prefix="["+JSON.stringify(session)+","
      const keep=JSON.stringify([session,active])
      let after
      try {
        do {
          const {entries,next}=await io.scan({prefix,after,limit:32})
          const now=clock()
          for(const {key,value} of entries){
            if(key===keep || value?.incarnation!==incarnation || key!==JSON.stringify([session,value.anchor]))continue
            if(Array.isArray(value.rows) && value.rows.every(r=>Number.isSafeInteger(r?.created) && now-r.created>=lifetime))
              await purge(key)
          }
          if(next===after)break
          after=next
        } while(after)
      } catch { note("scan-failed") }
    }),
    save:(session,anchor,epoch,rows)=>enqueue(async()=>{
      if(!session || !anchor || !epoch || !incarnation)return false
      const slot=JSON.stringify([session,anchor])
      try {
        await io.set(slot,{anchor,epoch,incarnation,rows})
        quarantine.delete(slot)
        return true
      } catch {
        note("save-failed")
        await purge(slot)
        return false
      }
    }),
    load:(session,anchor,scope,tools,retired={})=>enqueue(async()=>{
      if(!session || !anchor)return []
      const slot=JSON.stringify([session,anchor])
      if(quarantine.has(slot))return purge(slot)
      let record
      try { record=await io.get(slot) }
      catch { note("read-failed");return [] }
      if(!record)return []
      // A mismatch proves lack of access, not ownership of the other key.
      if(!incarnation || !record.incarnation || !record.epoch || record.anchor!==anchor)return []
      if(record.incarnation!==incarnation)
        return retired.run===record.incarnation ? purge(slot) : []
      if(record.epoch!==scope.epoch)
        return retired.epoch===record.epoch ? purge(slot) : []
      if(!Array.isArray(record.rows) || record.rows.length>8)return purge(slot)
      const now=clock()
      const live=record.rows.filter(row=>Number.isSafeInteger(row?.created) &&
        row.created<=now && now-row.created<lifetime)
      if(!live.length)return purge(slot)
      if(live.length!==record.rows.length){
        try { await io.set(slot,{...record,rows:live}) }
        catch { note("cleanup-failed");return [] }
      }
      const time=clock()
      return live.filter(row=>recover([row],scope,tools,time).size===1)
    })
  }
}

// The final synchronous guard must cover every item after the last await.
export async function releaseMany(current,scope,refs,authorize,now,commit) {
  if(!Array.isArray(refs)||refs.length<1||refs.length>6||
     !refs.every(ref=>typeof ref==="string"&&ref.length>0&&ref.length<=128))
    throw new Error("Invalid batch")
  const archive=current(), accepted=new Map()
  for(const ref of new Set(refs)){
    try { resolve(archive,scope,ref,now()) }
    catch { continue }
    const row=archive.get(ref)
    await authorize(scope,row.name,row.args)
    if(current()!==archive) return refs.map(()=>null)
    await authorize(scope,row.name,row.args)
    accepted.set(ref,row)
  }
  return refs.map(ref=>{
    const row=accepted.get(ref)
    if(!row || current()!==archive || archive.get(ref)!==row ||
       commit?.(scope,row.name,row.args)!==true)return null
    try { return resolve(archive,scope,ref,now()) }
    catch { return null }
  })
}
