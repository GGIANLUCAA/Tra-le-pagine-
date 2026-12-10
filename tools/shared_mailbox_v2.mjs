import {validateMailbox as validateV1} from './shared_mailbox_v1.mjs';
function validateV2(events,validateV1){
 const fail=()=>{throw Error("invalid receipt or envelope")};
 const legacy={"claude-ack-education-01":["ack","gpt-question-education-01"],"claude-ack-education-02":["ack","gpt-question-education-02"],"claude-ack-education-03":["ack","gpt-question-education-03"],"claude-ack-logistics-01":["ack","gpt-question-logistics-01"],"claude-ack-music-abc-20261210-01":["ack","gpt-result-music-abc-20261210-01"],"claude-result-music-abc-20261210-01":["result","gpt-result-music-abc-20261210-01"]};
 const id=x=>typeof x==="string"&&/^[a-z0-9][a-z0-9_-]{2,79}$/.test(x);
 if(!Array.isArray(events))fail();
 const seen=new Map(),normal=[],receipts=[],receiptKeys=new Set();
 for(const e of events){
  if(!e||!id(e.id)||seen.has(e.id))fail();
  const old=legacy[e.id],isLegacy=old&&e.kind===old[0]&&e.reply_to===old[1];
  if(old&&!isLegacy)fail();
  if(e.kind==="receipt"||isLegacy){
   const p=seen.get(e.reply_to),key=e.from+":"+e.reply_to;
   if(Object.keys(e).sort().join(",")!=="at,body,classification,from,id,kind,reply_to,thread,to,topic,v"||e.v!==1||!id(e.thread)||!id(e.topic)||e.classification!=="synthetic_public"||typeof e.body!=="string"||!e.body.trim()||e.body.length>4000||!/^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:Z|[+-]\d\d:\d\d)$/.test(e.at)||!Number.isFinite(Date.parse(e.at))||!p||!["question","result","error","progress"].includes(p.kind)||p.thread!==e.thread||p.topic!==e.topic||p.from!==e.to||p.to!==e.from||(!isLegacy&&receiptKeys.has(key)))fail();
   receiptKeys.add(key);receipts.push(e.id);
  }else{
   if(receipts.includes(e.reply_to))fail();
   normal.push(e);
  }
  seen.set(e.id,e);
 }
 return {threads:validateV1(normal),receipts};
}
export const validateMailboxV2 = events => validateV2(events, validateV1);
