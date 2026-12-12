export function projectActivities(events){
 const fail=m=>{throw Error(m)},id=x=>typeof x==="string"&&/^[a-z0-9][a-z0-9_-]{2,79}$/.test(x),date=x=>typeof x==="string"&&/^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:Z|[+-]\d\d:\d\d)$/.test(x)&&Number.isFinite(Date.parse(x));
 const transitions={proposed:["planned","in_progress","cancelled","blocked"],planned:["planned","in_progress","blocked","cancelled","completed"],in_progress:["blocked","completed","cancelled","planned"],blocked:["planned","in_progress","cancelled"],completed:[],cancelled:[]};
 if(!Array.isArray(events))fail("invalid history");
 const items=new Map(),ids=new Set();
 for(const e of events){
  if(!e||Object.keys(e).sort().join(",")!=="actor,at,classification,event_id,item_id,kind,previous,project,revision,scheduled_at,status,title,v"||e.v!==1||e.classification!=="synthetic_public"||!id(e.event_id)||!id(e.item_id)||!id(e.project)||!["GPT","Muse","AntiGem"].includes(e.actor)||!date(e.at)||!["task","appointment","deadline","publication"].includes(e.kind)||typeof e.title!=="string"||!e.title.trim()||e.title.length>200||!Object.hasOwn(transitions,e.status)||!Number.isSafeInteger(e.revision)||e.revision<1||(e.scheduled_at!==null&&!date(e.scheduled_at)))fail("invalid event");
  if(ids.has(e.event_id))fail("duplicate event");
  const p=items.get(e.item_id);
  if(!p){if(e.revision!==1||e.previous!==null||e.status!=="proposed")fail("invalid initial event");}
  else if(e.previous!==p.event_id||e.revision!==p.revision+1||e.project!==p.project||e.kind!==p.kind||!transitions[p.status].includes(e.status)||Date.parse(e.at)<Date.parse(p.at))fail("invalid transition");
  if(e.status==="planned"&&e.scheduled_at===null)fail("missing planned time");
  if(e.status==="completed"&&e.kind==="publication")fail("publication outcome not supported by synthetic pilot");
  ids.add(e.event_id);items.set(e.item_id,{...e});
 }
 const activities=[...items.values()].sort((a,b)=>a.item_id.localeCompare(b.item_id));
 const calendar=activities.filter(e=>e.scheduled_at!==null&&!["completed","cancelled"].includes(e.status)).sort((a,b)=>Date.parse(a.scheduled_at)-Date.parse(b.scheduled_at)||a.item_id.localeCompare(b.item_id)).map(e=>({item_id:e.item_id,project:e.project,kind:e.kind,title:e.title,status:e.status,scheduled_at:e.scheduled_at,source_event:e.event_id,classification:e.classification}));
 return {activities,calendar,external_verified_count:0};
}
