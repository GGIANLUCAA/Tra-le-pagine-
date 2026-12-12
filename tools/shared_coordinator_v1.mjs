// Shared-state read-only coordinator pilot. No network, secrets or production workflow.
export function transition(state,ledger,req){
 const allowed=["claim","checkpoint","release","uncertain","reconcile"];
 const actors=["GPT","Muse","AntiGem"];
 const codes=["read_only_started","read_only_checked","blocked","completed_read_only","unknown_external_result","native_readback_confirmed","handoff_released"];
 const keys=["operation","actor","task_id","expected_revision","event_id","at","code","proof_ref"];
 const fail=m=>{throw new Error(m)};
 if(!req||Object.keys(req).some(k=>!keys.includes(k)))fail("invalid request fields");
 if(!allowed.includes(req.operation)||!actors.includes(req.actor)||!codes.includes(req.code))fail("invalid operation actor or code");
 if(!Number.isSafeInteger(state.revision)||req.expected_revision!==state.revision)fail("stale revision");
 if(!/^[a-zA-Z0-9_-]{8,100}$/.test(req.event_id||"")||ledger.some(e=>e.event_id===req.event_id))fail("duplicate or invalid event");
 if(!/^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\+0[12]:00$/.test(req.at||"")||!Number.isFinite(Date.parse(req.at))||Date.parse(req.at)<Date.parse(state.updated_at))fail("invalid or stale timestamp");
 if(typeof req.task_id!=="string")fail("invalid task");
 if(!Array.isArray(state.tasks)||state.tasks.some(t=>!t||typeof t.id!=="string"||!t.id.trim())||new Set(state.tasks.map(t=>t.id)).size!==state.tasks.length)fail("invalid or duplicate task IDs");
 if(req.proof_ref!==undefined&&(!/^(?:queue\/[a-zA-Z0-9_./-]+|docs\/[a-zA-Z0-9_./-]+|run:[0-9]+|commit:[0-9a-f]{40}|issue:[0-9]+)$/.test(req.proof_ref)||req.proof_ref.includes("..")||/secret|token|private|signed|credential/i.test(req.proof_ref)))fail("invalid public proof reference");
 const s=JSON.parse(JSON.stringify(state)),task=s.tasks.find(t=>t.id===req.task_id);
 if(!task)fail("unknown task");
 if(["ads","catherine-grey"].includes(task.id))fail("task excluded from coordinator pilot");
 if(req.operation==="claim"){
   if(task.owner||task.external_result_uncertain)fail("owned or unresolved external result");
   if(req.code!=="read_only_started")fail("pilot is read-only");
   task.owner=req.actor;task.claim_event=req.event_id;
 }else{
   if(task.owner!==req.actor)fail("not task owner");
   if(req.operation==="uncertain"){if(req.code!=="unknown_external_result")fail("invalid uncertain code");task.external_result_uncertain=true;}
   else if(req.operation==="reconcile"){
     if(!task.external_result_uncertain||req.code!=="native_readback_confirmed"||!req.proof_ref)fail("readback proof required");
     task.external_result_uncertain=false;
   }else if(req.operation==="release"){
     if(task.external_result_uncertain)fail("reconcile before release");
     if(!["blocked","completed_read_only","handoff_released"].includes(req.code))fail("invalid release code");
     task.owner=null;delete task.claim_event;
   }else if(req.operation==="checkpoint"){
     if(task.external_result_uncertain||req.code!=="read_only_checked"||!req.proof_ref)fail("read-only proof required");
   }
 }
 task.coordination={at:req.at,code:req.code,event_id:req.event_id,...(req.proof_ref?{proof_ref:req.proof_ref}:{})};
 s.revision++;s.updated_at=req.at;
 const e={event_id:req.event_id,at:req.at,actor:req.actor,action:"coordinator_"+req.operation,task_id:req.task_id,prior_revision:state.revision,revision:s.revision,result:req.code,proof_ref:req.proof_ref||null,external_writes:0,paid_calls:0};
 return {state:s,event:e};
}

function runTests(){
 let n=0; const ok=(x)=>{if(!x)throw new Error("assertion failed");n++};const rejects=(f)=>{let r=false;try{f()}catch{r=true}ok(r)};
 const original={revision:2,updated_at:"2026-12-10T20:35:00+01:00",global_publication_hold:true,tasks:[{id:"pilot-test",owner:null,status:"HOLD",approval:"preserve",open_gates:["rights"]},{id:"ads",owner:null}]};
 const r={operation:"claim",actor:"GPT",task_id:"pilot-test",expected_revision:2,event_id:"pilot-claim-001",at:"2026-12-10T20:38:00+01:00",code:"read_only_started"};
 const a=transition(original,[],r);ok(a.state.tasks[0].owner==="GPT");ok(original.tasks[0].owner===null);ok(a.state.global_publication_hold===true);ok(a.state.tasks[0].approval==="preserve");ok(a.state.tasks[0].status==="HOLD");
 rejects(()=>transition(a.state,[a.event],{...r,actor:"Muse",expected_revision:3,event_id:"pilot-claim-002"}));
 rejects(()=>transition(a.state,[a.event],{...r,expected_revision:2,event_id:"pilot-stale-001"}));
 rejects(()=>transition(a.state,[a.event],{...r,expected_revision:3}));
 rejects(()=>transition(original,[],{...r,operation:"publish"}));
 rejects(()=>transition(original,[],{...r,task_id:"ads"}));
 rejects(()=>transition(original,[],{...r,proof_ref:"https://private.example"}));
 rejects(()=>transition(original,[],{...r,at:"2026-12-09T20:38:00+01:00"}));
 const checkpoint={...r,operation:"checkpoint",expected_revision:3,event_id:"pilot-check-001",code:"read_only_checked",proof_ref:"run:123"};
 rejects(()=>transition(a.state,[a.event],{...checkpoint,actor:"Muse"}));
 rejects(()=>transition(a.state,[a.event],{...checkpoint,proof_ref:undefined}));
 const c=transition(a.state,[a.event],checkpoint);ok(c.state.revision===4);
 const u=transition(c.state,[a.event,c.event],{...r,operation:"uncertain",expected_revision:4,event_id:"pilot-uncertain-001",code:"unknown_external_result"});ok(u.state.tasks[0].external_result_uncertain===true);
 const rel={...r,operation:"release",expected_revision:5,event_id:"pilot-release-001",code:"handoff_released"};
 rejects(()=>transition(u.state,[a.event,c.event,u.event],rel));
 const rec={...r,operation:"reconcile",expected_revision:5,event_id:"pilot-reconcile-001",code:"native_readback_confirmed",proof_ref:"run:456"};
 rejects(()=>transition(u.state,[],{...rec,proof_ref:undefined}));
 const v=transition(u.state,[],rec);ok(v.state.tasks[0].external_result_uncertain===false);
 const z=transition(v.state,[],{...rel,expected_revision:6});ok(z.state.tasks[0].owner===null);ok(z.state.tasks[0].approval==="preserve");ok(z.state.tasks[0].open_gates[0]==="rights");
 const m=transition(z.state,[],{...r,actor:"Muse",expected_revision:7,event_id:"pilot-muse-001"});ok(m.state.tasks[0].owner==="Muse");ok(m.state.tasks[0].status==="HOLD");
 rejects(()=>transition({...original,tasks:[...original.tasks,{...original.tasks[0]}]},[],r));
 rejects(()=>transition({...original,tasks:[...original.tasks,{id:""}]},[],r));
 rejects(()=>transition({...original,tasks:null},[],r));
 return n;
}
export { runTests };
