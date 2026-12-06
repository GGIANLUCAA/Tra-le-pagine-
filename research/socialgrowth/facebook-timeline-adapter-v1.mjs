// Research-only pure reader. No network, writes, public metric persistence or automatic editorial decisions.
export function summarizeTimeline(payload){
  const valid=x=>typeof x==="number"&&Number.isFinite(x)&&x>=0;
  const count=x=>valid(x)&&Number.isSafeInteger(x)?x:null;
  if(!payload||!Array.isArray(payload.timeline))return {status:"UNAVAILABLE",automaticActions:false};
  const rows=payload.timeline.filter(r=>r&&r.platform==="facebook"&&typeof r.date==="string"&&/^\d{4}-\d{2}-\d{2}$/.test(r.date)).sort((a,b)=>a.date.localeCompare(b.date));
  if(!rows.length)return {status:"UNAVAILABLE",automaticActions:false};
  const identities=new Set(rows.map(r=>r.platformPostId));
  if(identities.size!==1||typeof rows[0].platformPostId!=="string"||!rows[0].platformPostId||new Set(rows.map(r=>r.date)).size!==rows.length)return {status:"IDENTITY_OR_DATE_HOLD",automaticActions:false};
  const last=rows.at(-1),first=rows[0],flags=[];
  const views=count(last.views),reach=count(last.reach),follows=count(last.follows),shares=count(last.shares);
  const c=last.retentionCurve,retention={};
  if(c&&typeof c==="object"&&!Array.isArray(c))for(const k of ["0","1","2","3","5","7","10","20","30","40"]){const v=c[k];retention[k]=valid(v)&&v<=1?v:null}
  const known=Object.entries(retention).filter(([k,v])=>v!==null);
  if(!known.length)flags.push("RETENTION_UNAVAILABLE");
  if(known.some(([k,v],i)=>i>0&&v>known[i-1][1]+0.0001))flags.push("RETENTION_NOT_MONOTONIC");
  if(views===null||views<100)flags.push("SMALL_OR_UNKNOWN_EXPOSURE");
  if(follows===null)flags.push("FOLLOW_ATTRIBUTION_MISSING");
  if(!last.audienceTypes||!Object.keys(last.audienceTypes).length)flags.push("AUDIENCE_BREAKDOWN_MISSING");
  if(!last.impressionSources||!Object.keys(last.impressionSources).length)flags.push("TRAFFIC_SOURCE_MISSING");
  if(rows.some((r,i)=>i>0&&count(r.views)!==null&&count(rows[i-1].views)!==null&&r.views<rows[i-1].views))flags.push("COUNTER_DECREASE");
  return {status:"DIAGNOSTIC_ONLY",observations:rows.length,latestDate:last.date,views,reach,follows,shares,retention,flags,observedViewDifference:count(first.views)!==null&&views!==null&&views>=first.views&&rows.length>1?views-first.views:null,followRatioPer1000Views:views!==null&&views>0&&follows!==null?1000*follows/views:null,ratioMeaning:"Provider-attributed follows per reported views, not unique-person conversion; semantics and account totals require reconciliation.",automaticActions:false};
}

export function selfTest(){
 const row={platform:"facebook",platformPostId:"page_post",date:"2026-01-01",views:100,reach:30,follows:1,shares:2,retentionCurve:{"0":1,"3":0.5,"7":0.2},audienceTypes:{},impressionSources:{}};
 const p=r=>({timeline:r}),a=summarizeTimeline(p([row])),b=summarizeTimeline(p([{...row,date:"2026-01-02",views:120},row]));
 const tests=[a.status==="DIAGNOSTIC_ONLY",a.followRatioPer1000Views===10,a.retention["3"]===0.5,a.retention["5"]===null,a.observedViewDifference===null,a.flags.includes("AUDIENCE_BREAKDOWN_MISSING"),a.flags.includes("TRAFFIC_SOURCE_MISSING"),b.observedViewDifference===20,summarizeTimeline(p([{...row,follows:undefined}])).follows===null,summarizeTimeline(p([{...row,follows:0}])).follows===0,summarizeTimeline(p([{...row,views:0}])).followRatioPer1000Views===null,summarizeTimeline(p([{...row,views:12}])).flags.includes("SMALL_OR_UNKNOWN_EXPOSURE"),summarizeTimeline(p([{...row,retentionCurve:{"0":0.5,"3":0.9}}])).flags.includes("RETENTION_NOT_MONOTONIC"),summarizeTimeline(p([{...row,retentionCurve:{}}])).flags.includes("RETENTION_UNAVAILABLE"),summarizeTimeline(p([{...row,retentionCurve:{"0":2}}])).retention["0"]===null,summarizeTimeline(p([row,row])).status==="IDENTITY_OR_DATE_HOLD",summarizeTimeline(p([row,{...row,platformPostId:"other",date:"2026-01-02"}])).status==="IDENTITY_OR_DATE_HOLD",summarizeTimeline(p([row,{...row,views:90,date:"2026-01-02"}])).flags.includes("COUNTER_DECREASE"),summarizeTimeline(p([])).status==="UNAVAILABLE",summarizeTimeline(null).status==="UNAVAILABLE",a.automaticActions===false];return {passed:tests.filter(Boolean).length,total:tests.length}
}
