// Universal synthetic-only mailbox validator. No network, permissions, execution or real data.
export function validateMailbox(events){
 const fail=(reason)=>{throw Error(reason)};
 const id=x=>typeof x==="string"&&/^[a-z0-9][a-z0-9_-]{2,79}$/.test(x);
 const actors=["GPT","Muse","AntiGem"],types=["request","ack","question","answer","progress","result","error","cancel"];
 if(!Array.isArray(events))fail("invalid mailbox");
 const byId=new Map(), threads=new Map();
 for(const e of events){
  if(!e||Object.keys(e).sort().join(",")!=="at,body,classification,from,id,kind,reply_to,thread,to,topic,v")fail("invalid fields");
  if(e.v!==1||!id(e.id)||!id(e.thread)||!id(e.topic)||!types.includes(e.kind)||!actors.includes(e.from)||!actors.includes(e.to)||e.from===e.to||e.classification!=="synthetic_public"||typeof e.body!=="string"||!e.body.trim()||e.body.length>4000||!/^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:Z|[+-]\d\d:\d\d)$/.test(e.at)||!Number.isFinite(Date.parse(e.at)))fail("invalid envelope");
  if(byId.has(e.id))fail("duplicate message ID");
  if(e.kind==="request"){
   if(e.thread!==e.id||e.reply_to!==null||threads.has(e.thread))fail("invalid new thread");
   threads.set(e.thread,{request:e,acked:false,terminal:false,questions:new Set()});
  }else{
   const t=threads.get(e.thread),p=byId.get(e.reply_to);
   if(!t||!p||p.thread!==e.thread||p.from!==e.to||p.to!==e.from||e.topic!==t.request.topic)fail("invalid reply correlation");
   if(t.terminal)fail("closed thread");
   if(e.kind==="ack"){if(t.acked||p.kind!=="request"||e.from!==t.request.to)fail("invalid ack");t.acked=true;}
   else if(e.kind==="cancel"){if(e.from!==t.request.from)fail("only requester can request cancellation");t.terminal=true;}
   else {
    if(!t.acked)fail("ack required");
    if(["progress","result","error","question"].includes(e.kind)&&e.from!==t.request.to)fail("invalid responder");
    if(e.kind==="question")t.questions.add(e.id);
    if(e.kind==="answer"){if(p.kind!=="question"||!t.questions.has(p.id)||e.from!==t.request.from)fail("invalid answer");t.questions.delete(p.id);}
    if(["result","error"].includes(e.kind)){if(t.questions.size&&e.kind==="result")fail("unanswered question");t.terminal=true;}
   }
  }
  byId.set(e.id,e);
 }
 return Array.from(threads.entries()).map(([thread,t])=>({thread,topic:t.request.topic,from:t.request.from,to:t.request.to,status:t.terminal?"closed":t.acked?"acknowledged":"pending",open_questions:t.questions.size}));
}

function runTests(){
 let n=0;const ok=x=>{if(!x)throw Error("test "+(n+1));n++};const reject=f=>{let b=false;try{f()}catch{b=true}ok(b)};
 const r={v:1,id:"test-001",thread:"test-001",kind:"request",from:"GPT",to:"Muse",topic:"demo",at:"2026-12-10T21:00:19+01:00",reply_to:null,classification:"synthetic_public",body:"Synthetic request"};
 const a={...r,id:"test-002",kind:"ack",from:"Muse",to:"GPT",reply_to:r.id};
 const q={...a,id:"test-003",kind:"question"};
 const ans={...r,id:"test-004",kind:"answer",reply_to:q.id};
 const done={...a,id:"test-005",kind:"result"};
 ok(validateMailbox([r])[0].status==="pending");ok(validateMailbox([r,a])[0].status==="acknowledged");
 ok(validateMailbox([r,a,q])[0].open_questions===1);ok(validateMailbox([r,a,q,ans])[0].open_questions===0);ok(validateMailbox([r,a,q,ans,done])[0].status==="closed");
 reject(()=>validateMailbox([r,r]));reject(()=>validateMailbox([r,done]));reject(()=>validateMailbox([r,a,a]));reject(()=>validateMailbox([r,a,q,done]));reject(()=>validateMailbox([r,a,{...done,reply_to:"unknown"}]));
 reject(()=>validateMailbox([r,a,{...done,thread:"other"}]));reject(()=>validateMailbox([r,a,{...done,topic:"other"}]));reject(()=>validateMailbox([r,a,done,{...done,id:"test-006"}]));reject(()=>validateMailbox([{...r,classification:"private"}]));reject(()=>validateMailbox([{...r,from:"other"}]));
 reject(()=>validateMailbox([{...r,extra:"x"}]));reject(()=>validateMailbox([{...r,body:""}]));reject(()=>validateMailbox([{...r,thread:"other"}]));
 const rr={...r,id:"test-007",thread:"test-007",from:"Muse",to:"GPT",topic:"code"};ok(validateMailbox([r,rr])[1].from==="Muse");
 const cancel={...r,id:"test-008",kind:"cancel",reply_to:a.id};ok(validateMailbox([r,a,cancel])[0].status==="closed");
 reject(()=>validateMailbox([r,a,{...a,id:"test-009",kind:"cancel"}]));reject(()=>validateMailbox([r,a,{...a,id:"test-010",kind:"answer"}]));ok(validateMailbox([r,a,{...done,kind:"error"}])[0].status==="closed");
 return n;
}
export {runTests};
