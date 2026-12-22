import { randomUUID } from "node:crypto"

// A local, zero-usage tool step. OpenCode performs the normal permission
// checks and executes the call. Only operator configuration supplies input.
export const localPrefix = "call_mcp_refresh_"

function localStep(model, target, call_id) {
  const { name, code, input } = target
  const id = (code ? "ctc_" : "fc_") + call_id
  const item = {type:code ? "custom_tool_call" : "function_call", id, call_id, name,
    status:"completed", [code ? "input" : "arguments"]:input}
  const response = {id:"resp_" + call_id, object:"response", model,
    created_at:Math.floor(Date.now()/1000),status:"in_progress",output:[]}
  const usage = {input_tokens:0,output_tokens:0,total_tokens:0,
    input_tokens_details:{cached_tokens:0},output_tokens_details:{reasoning_tokens:0}}
  const kind = code ? "custom_tool_call_input" : "function_call_arguments"
  const position = {output_index:0,item_id:id}
  const events = [
    {type:"response.created",response},
    {type:"response.output_item.added",output_index:0,
      item:{...item,status:"in_progress",[code ? "input" : "arguments"]:""}},
    {type:"response."+kind+".delta",...position,delta:input},
    {type:"response."+kind+".done",...position,name,[code ? "input" : "arguments"]:input},
    {type:"response.output_item.done",output_index:0,item},
    {type:"response.completed",response:{...response,status:"completed",output:[item],usage}},
  ]
  const stream = events.map((event,sequence_number) =>
    "event: "+event.type+"\ndata: "+JSON.stringify({...event,sequence_number})+"\n\n").join("")
  return new Response(stream,{headers:{"content-type":"text/event-stream"}})
}

export function refreshTarget(info, rule) {
  const input = JSON.stringify(rule.args)
  if (!info.options.codemode) return {name:info.id,input,code:false}
  if (!/^[A-Za-z_]\w*\.[A-Za-z_]\w*$/.test(rule.tool) || input.includes('"__proto__"')) return
  return {name:"execute",code:true,input:"return await tools."+rule.tool+"("+input+")"}
}

export async function localRefresh(ctx) {
  const pending = new Map()
  const issued = new Map()
  const key = r => JSON.stringify([r.sessionID,r.agent])
  const filter = {providerID:"openai"}
  await ctx.session.hook("http.request",async event=>{
    if (event.kind !== "primary") return
    const job = pending.get(key(event))
    if (!job) return
    const request = event.request
    if (event.response || request.method !== "POST" || !new URL(request.url).pathname.endsWith("/responses")) {
      throw new Error("Local refresh requires OpenAI Responses over HTTP")
    }
    const data = await request.clone().json()
    const user = data.input?.at(-1)
    const content = user?.content
    const text = Array.isArray(content) ? content.find(p => p.type==="input_text" && p.text===job.question)?.text : content
    const {target} = job
    if (pending.get(key(event)) !== job || !data.stream || user?.role!=="user" || text!==job.question ||
        !data.tools?.some(t=>t.name===target.name && t.type===(target.code ? "custom" : "function"))) {
      throw new Error("Unmatched local refresh request")
    }
    pending.delete(key(event))
    const id = localPrefix + randomUUID().replaceAll("-","")
    event.response = localStep(data.model,target,id)
    issued.set(key(event),id)
  },filter)
  await ctx.session.hook("experimental.ws.send",event=>{
    if (event.kind==="primary" && pending.has(key(event))) throw new Error("Local refresh requires HTTP")
  },filter)
  function open(request,question,target) {
    if (request.model?.providerID!=="openai" || !target || !request.tools[target.name]) {
      throw new Error("Local refresh needs the pinned OpenAI tool")
    }
    pending.set(key(request),{question,target})
  }
  function expected(request) {
    const id = issued.get(key(request))
    issued.delete(key(request))
    pending.delete(key(request))
    return id
  }
  return {open,expected}
}
