// Isolated fixture only. Never write summaries into the host transcript.
import { createHash } from "node:crypto"
export const NAME="mcp_history_read"
export const scopeKey=s=>JSON.stringify([s.sessionID,s.agent,s.epoch])
export const summary=(key,call,text)=>JSON.stringify({
  snapshot:true,ref:createHash("sha256").update(JSON.stringify([key,call.call_id,call.name,call.arguments,text])).digest("base64url").slice(0,22),
  bytes:Buffer.byteLength(text),excerpt:Array.from(text).slice(0,64).join("")
})

export function resolve(archive,scope,ref,now=Date.now()) {
  const saved=archive?.get(ref)
  if (!saved || (saved.expires !== undefined && (now < saved.created || now >= saved.expires)) || saved.key!==scopeKey(scope) || !scope.grants?.some(g=>g.name===saved.name && g.args===saved.args)) throw new Error("Snapshot unavailable")
  return saved.text
}

export function boundary(items) {
  const seen=new Set()
  let current=-1
  for (let i=0;i<items.length;i++){
    const x=items[i]
    if (!x || typeof x!=="object") return -1
    if (x.type==="function_call"){
      const result=items[++i]
      if (x.status!=="completed" || !x.call_id || seen.has(x.call_id) || typeof x.arguments!=="string" ||
          result?.type!=="function_call_output" || result.call_id!==x.call_id ||
          (result.status && result.status!=="completed") || current<0) return -1
      seen.add(x.call_id)
      continue
    }
    if (x.type!=="message" || !["assistant","user","developer","system"].includes(x.role)) return -1
    if (x.role==="user"){
      const end=items[i-1]
      if (current>=0 && (end.role!=="assistant" || end.status!=="completed" ||
          !Array.isArray(end.content) || !end.content.some(p=>p?.type==="output_text" && typeof p.text==="string" && p.text.trim()))) return -1
      current=i
    }
  }
  return current
}

// Opt-in only for the known structured OCR serializer. Every linked value
// must round-trip from an earlier visible, authorized original in this frame.
function layout(text){
  if(!text.startsWith("{"))return
  try {
    const data=JSON.parse(text), orders=new Map()
    if(JSON.stringify(data,null,2)!==text)return
    const visit=(v,d)=>{
      if(d>32)throw Error()
      if(!v || typeof v!=="object")return v
      if(Array.isArray(v))return v.map(x=>visit(x,d+1))
      const keys=Object.keys(v),shape=JSON.stringify([...keys].sort())
      if(orders.has(shape) && JSON.stringify(orders.get(shape))!==JSON.stringify(keys))throw Error()
      orders.set(shape,keys)
      if(orders.size>16)throw Error()
      return Object.fromEntries(keys.map(k=>[k,visit(v[k],d+1)]).sort(([x],[y])=>x<y?-1:x>y?1:0))
    }
    return {data,orders,canonical:JSON.stringify(visit(data,0))}
  }catch{return}
}

function replay(value,orders){
  if(!value || typeof value!=="object")return value
  if(Array.isArray(value))return value.map(x=>replay(x,orders))
  const keys=orders.get(JSON.stringify(Object.keys(value).sort()))
  return Object.fromEntries(keys.map(k=>[k,replay(value[k],orders)]))
}

export function fold(request,scope,trusted) {
  const archive=new Map(scope.saved), key=scopeKey(scope)
  const tools=new Set(request.tools.filter(t=>t.type==="function").map(t=>t.name))
  const current=boundary(request.input)
  const originals=new Map(), anchors=new Map(), bases=new Map()
  const usable=(tools.has(NAME) || scope.inline) && scope.sessionID && scope.agent && scope.epoch &&
    !("previous_response_id" in request || "conversation" in request) &&
    (!("tool_choice" in request) || request.tool_choice==="auto")
  const input=request.input.map((part,i)=>{
    const call=request.input[i-1]
    if(part?.type!=="function_call_output") return part
    if(scope.native && call?.type==="function_call" && scope.managed.includes(call.name)){
      if(!tools.has(call.name) || call.call_id!==part.call_id ||
         !scope.grants.some(g=>g.name===call.name && g.args===call.arguments))
        return {...part,output:"Snapshot unavailable"}
    }
    if(current<0){
      // No safe turn boundary. Only pass through paired, permitted source data.
      if(call?.type!=="function_call" || call.call_id!==part.call_id || call.name===NAME)
        return {...part,output:"Snapshot unavailable"}
    } else if (i>=current) return part
    if (call.name===NAME){
      let previous
      try {
        const {ref,refs}=JSON.parse(call.arguments)
        if(Array.isArray(refs) && refs.length<=6){
          const out=JSON.parse(part.output)
          if(Array.isArray(out) && out.length===refs.length){
            const checked=refs.map((id,i)=>typeof out[i]==="string" && archive.get(id)?.text===out[i]?id:null)
            if(checked.some(Boolean))return {...part,output:JSON.stringify(checked)}
          }
        } else previous=archive.get(ref)
      } catch {}
      return {...part,output:previous && part.output===previous.text ? previous.output : "Snapshot unavailable"}
    }
    const allowed=scope.grants.some(g=>g.name===call.name && g.args===call.arguments)
    if(!allowed && !scope.managed?.includes(call.name)) return part
    if(!allowed || !tools.has(call.name) || !trusted.has(part.call_id)) return {...part,output:"Snapshot unavailable"}
    if(current<0 || !usable) return part
    const text=part.output
    if(typeof text!=="string" || text.length<1024 || Buffer.byteLength(text)>64000) return part
    if(scope.inline){
      const group=JSON.stringify([call.name,call.arguments,text])
      if(!originals.has(group)){
        const resource=JSON.stringify([call.name,call.arguments])
        const list=bases.get(resource)??[]
        const parsed=scope.ordered && layout(text)
        if(parsed){
          const id=JSON.stringify([call.name,call.arguments,parsed.canonical])
          const anchor=anchors.get(id)
          if(anchor){
            const output=JSON.stringify({same_json_from:anchor.id,indent:2,key_order:[...parsed.orders.values()]})
            if(Buffer.byteLength(output)<Buffer.byteLength(text) &&
                JSON.stringify(replay(anchor.data,parsed.orders),null,2)===text)
              return {...part,output}
          }
        }
        if(scope.native && scope.delta && scope.managed.includes(call.name)){
          const output=deltaMarker(list,scope.delta,text,scope.deltaFault)
          if(output){scope.onDelta?.(call.call_id);return {...part,output}}
          if(list.length<8){
            list.push({id:call.call_id,text})
            bases.set(resource,list)
          }
        }
        if(parsed){
          const id=JSON.stringify([call.name,call.arguments,parsed.canonical])
          if(!anchors.has(id))anchors.set(id,{id:call.call_id,data:parsed.data})
        }
        originals.set(group,call.call_id)
        return part
      }
      return {...part,output:JSON.stringify({identical_text_from:originals.get(group)})}
    }
    const output=summary(key,call,text)
    archive.set(JSON.parse(output).ref,{key,text,name:call.name,args:call.arguments,output})
    return {...part,output}
  })
  return {body:{...request,input},archive}
}

const digest=text=>createHash("sha256").update(text).digest("base64url")
function splicePatch(a,b){
  const left=Array.from(a),right=Array.from(b)
  let start=0,end=0
  const n=Math.min(left.length,right.length)
  while(start<n && left[start]===right[start])start++
  while(start+end<n && left.at(-1-end)===right.at(-1-end))end++
  return {splice:[start,left.length-start-end,right.slice(start,right.length-end).join("")]}
}

// The caller supplies a previously authorized original from this very frame.
// The digest detects reconstruction errors. It never grants access.
export function restoreDelta(id,original,patch){
  try {
    if(!id || id!==patch.from || typeof original!=="string")return null
    if(patch.box && !patch.splice){
      const out=moveBoxes(original,patch)
      return out && digest(out)===patch.sha256?out:null
    }
    const chars=Array.from(original)
    if(!Array.isArray(patch.splice)||patch.splice.length!==3)return null
    const [i,n,s]=patch.splice
    if(!Number.isSafeInteger(i)||!Number.isSafeInteger(n)||i<0||n<0||i+n>chars.length||typeof s!=="string")return null
    const out=chars.slice(0,i).join("")+s+chars.slice(i+n).join("")
    return digest(out)===patch.sha256 ? out : null
  }catch{return null}
}

function deltaMarker(list,mode,content,fault){
  const size=Buffer.byteLength(content)
  let best=null
  for(const anchor of list){
    let edit
    if(mode==="splice")edit=splicePatch(anchor.text,content)
    else if(mode==="bbox" || mode==="ocr")edit=bboxPatch(anchor.text,content,mode==="ocr")
    if(!edit)continue
    const patch={from:anchor.id,...edit,sha256:digest(content)}
    const wire=JSON.stringify(patch)
    if(Buffer.byteLength(wire)*4>=3*size || (best && Buffer.byteLength(best)<=Buffer.byteLength(wire)))continue
    const check=JSON.parse(wire)
    if(fault==="corrupt")check.sha256="damaged"
    if(restoreDelta(anchor.id,fault==="missing"?undefined:anchor.text,check)===content)best=wire
  }
  return best
}

const fields=["min_x","min_y","width","height"]
function boxes(v){
  return Array.isArray(v?.lines) && v.lines.length>0 && v.lines.every(r=>
    r?.bbox && Object.keys(r.bbox).length===4 && fields.every(k=>Number.isFinite(r.bbox[k])))
}

function bboxPatch(original,content,mixed){
  const a=layout(original),b=layout(content)
  if(!boxes(a?.data)||!boxes(b?.data))return null
  let rows
  if(a.data.lines.length!==b.data.lines.length || a.data.full_text!==b.data.full_text){
    if(!mixed || ![a,b].every(({data})=>data.lines.length<=256 &&
      data.line_count===data.lines.length && data.lines.every(r=>typeof r.text==="string") &&
      data.full_text===data.lines.map(r=>r.text).join("\n")))return null
    const index=new Map(a.data.lines.map((r,i)=>[r.text,i]))
    rows=b.data.lines.map(r=>index.get(r.text)??r.text)
    if(!rows.some(Number.isInteger))return null
  }
  const box={}
  for(const k of fields){
    const values=b.data.lines.map(r=>r.bbox[k])
    if(rows || values.some((x,i)=>x!==a.data.lines[i].bbox[k])){
      box[k]=values.every(x=>x===values[0])?values[0]:values
    }
  }
  if(!Object.keys(box).length)return null
  return {box,rows,key_order:[...b.orders.values()]}
}

function moveBoxes(original,patch){
  const parsed=layout(original)
  if(!boxes(parsed?.data)||!Array.isArray(patch.key_order)||patch.key_order.length>16)return null
  const {data}=parsed
  if("rows" in patch){
    const {rows}=patch
    if(!Array.isArray(rows)||!rows.length||rows.length>256||Object.keys(patch.box).length!==4)return null
    const lines=data.lines
    if(!rows.every(x=>typeof x==="string" || (Number.isInteger(x) && x>=0 && x<lines.length)))return null
    data.lines=rows.map(x=>{
      const base=lines[typeof x==="string"?0:x]
      return {...base,bbox:{...base.bbox},text:typeof x==="string"?x:base.text}
    })
    data.line_count=rows.length
    data.full_text=data.lines.map(r=>r.text).join("\n")
  }
  for(const [k,val] of Object.entries(patch.box)){
    if(!fields.includes(k))return null
    if(Array.isArray(val)){
      if(val.length!==data.lines.length||!val.every(Number.isFinite))return null
    }else if(!Number.isFinite(val))return null
    for(const [i,r] of data.lines.entries())r.bbox[k]=Array.isArray(val)?val[i]:val
  }
  const orders=new Map(patch.key_order.map(keys=>[JSON.stringify([...keys].sort()),keys]))
  return JSON.stringify(replay(data,orders),null,2)
}
