import { readEvents } from "./lib/sse";
export const base=(import.meta.env.VITE_API_URL||'').replace(/\/$/,'');
export async function api(path,token,body,method=body===undefined?'GET':'POST'){
 const r=await fetch(base+path,{method,headers:{...(token?{Authorization:`Bearer ${token}`} : {}),...(body!==undefined?{'Content-Type':'application/json'}:{})},body:body===undefined?undefined:JSON.stringify(body)});
 const data=await r.json().catch(()=>null); if(!r.ok){const e=new Error(typeof data?.detail==='string'?data.detail:JSON.stringify(data?.detail||`HTTP ${r.status}`));e.status=r.status;throw e;} return data;
}
export async function streamChat(token,body,onEvent,signal){
 const response=await fetch(base+'/api/chat',{method:'POST',headers:{Authorization:`Bearer ${token}`,'Content-Type':'application/json'},body:JSON.stringify(body),signal});
 let doneEvent=false;
 await readEvents(response,(event,data)=>{onEvent(event,data);if(event==='done')doneEvent=true;});
 if(!doneEvent) throw new Error('Stream interrupted. Check cart and orders before retrying.');
}
