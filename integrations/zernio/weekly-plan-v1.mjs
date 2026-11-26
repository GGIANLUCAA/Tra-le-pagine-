// ArtVision weekly planner. Pure plan only: never uploads, schedules or publishes.
// Input manifests and output plans are private; do not commit them to the public repository.
// Upload window: 48h before release (Zernio temporary uploads expire in 7 days).
// Provider limits and Meta rules must be rechecked before activating any writer.
export function planWeek({startDate,perDay=3,customTimes=null,items=[],existing=[],checkedAt,now,liveAuditComplete=false,providerAuditComplete=false}) {
  if(![3,5,10].includes(perDay))throw Error("DAILY_RATE_MUST_BE_3_5_OR_10");
  if(!/^\d{4}-\d{2}-\d{2}$/.test(startDate))throw Error("INVALID_START_DATE");
  const start=new Date(startDate+"T00:00:00Z");
  if(!Number.isFinite(+start)||start.toISOString().slice(0,10)!==startDate)throw Error("INVALID_START_DATE");
  const current=new Date(now), audit=new Date(checkedAt);
  if(!Number.isFinite(+current)||!Number.isFinite(+audit)||current-audit>15*60000||audit>current||!liveAuditComplete||!providerAuditComplete)throw Error("FRESH_COMPLETE_DUPLICATE_AUDIT_REQUIRED");
  const tz="Europe/Rome";
  const fmt=new Intl.DateTimeFormat("en-CA",{timeZone:tz,year:"numeric",month:"2-digit",day:"2-digit",hour:"2-digit",minute:"2-digit",hourCycle:"h23"});
  const local=(d)=>{let a=Object.fromEntries(fmt.formatToParts(d).map(x=>[x.type,x.value]));return `${a.year}-${a.month}-${a.day}T${a.hour}:${a.minute}`;};
  const utc=(s)=>{const nominal=Date.parse(s+":00Z");for(const offset of [60,120]){const d=new Date(nominal-offset*60000);if(local(d)===s)return d;}throw Error("UNRESOLVED_LOCAL_TIME");};
  const times=customTimes??(perDay===3?["08:30","13:00","20:30"]:perDay===5?["08:00","11:00","14:00","17:00","20:30"]:["08:00","09:30","11:00","12:30","14:00","15:30","17:00","18:30","20:00","21:30"]);
  if(!Array.isArray(times)||times.length!==perDay||times.some(t=>!/^([01]\d|2[0-3]):[0-5]\d$/.test(t))||new Set(times).size!==perDay)throw Error("INVALID_CUSTOM_TIMES");
  const minutes=times.map(t=>Number(t.slice(0,2))*60+Number(t.slice(3)));
  if(minutes.some((m,i)=>i>0&&m-minutes[i-1]<60))throw Error("UNORDERED_OR_TOO_CLOSE_SLOTS");
  const used=new Set(existing.flatMap(x=>[x.contentId,x.videoSha256,x.workId].filter(Boolean)));
  const occupied=new Set(existing.map(x=>x.scheduledFor).filter(Boolean).map(x=>new Date(x).toISOString()));
  const slots=[], rejected=[];
  for(let d=0;d<7;d++){const date=new Date(+start+d*86400000).toISOString().slice(0,10);for(const time of times){const wall=date+"T"+time, instant=utc(wall);if(instant>current && !occupied.has(instant.toISOString()))slots.push({local:wall,scheduledFor:instant.toISOString(),timezone:tz,content:null});}}
  let k=0;
  for(const item of items){
    const sha=x=>typeof x==="string"&&/^[a-f0-9]{64}$/i.test(x);
    let why=null;
    if(!item||!item.contentId||!item.workId||!item.caption||!item.title||!sha(item.videoSha256)||!sha(item.coverSha256))why="INCOMPLETE_MANIFEST";
    else if(item.publicationAuthorized!==true||item.rightsVerified!==true||item.qaPassed!==true||item.coverVerified!==true||item.ownerDefect===true)why="PUBLICATION_GATE";
    else if(item.coverWidth!==1080||item.coverHeight!==1920||item.coverMime!=="image/jpeg"||!(item.coverBytes>0&&item.coverBytes<=10000000))why="COVER_GATE";
    else if(!Number.isFinite(item.durationSeconds)||item.durationSeconds<3||item.durationSeconds>14400)why="DURATION_GATE";
    else if([item.contentId,item.videoSha256,item.workId].some(x=>used.has(x)))why="DUPLICATE";
    if(why){rejected.push({id:item?.contentId??null,reason:why});continue;}
    if(k>=slots.length){rejected.push({id:item.contentId,reason:"NO_FREE_SLOT"});continue;}
    [item.contentId,item.videoSha256,item.workId].forEach(x=>used.add(x));
    slots[k++].content={contentId:item.contentId,workId:item.workId,videoSha256:item.videoSha256,coverSha256:item.coverSha256,route:item.durationSeconds<=60?"reel":"feed_video",uploadNotBefore:new Date(Date.parse(slots[k-1].scheduledFor)-48*3600000).toISOString()};
  }
  return {mode:"PLAN_ONLY_NO_NETWORK_NO_PUBLICATION",timezone:tz,perDay,slots,assigned:k,rejected};
}
