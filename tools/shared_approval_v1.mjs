// Read-only approval evidence evaluator. No network, no external actions, no identity authentication.
export function assess(request,decisions,now){
 const hold=(reason)=>({status:"HOLD",reason,publication_authorized:false,spend_authorized:false});
 const hash=x=>typeof x==="string"&&/^[a-f0-9]{64}$/.test(x);
 const date=x=>typeof x==="string"&&/^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:Z|[+-]\d\d:\d\d)$/.test(x)&&Number.isFinite(Date.parse(x));
 const safeId=x=>typeof x==="string"&&/^[A-Za-z0-9_-]{1,100}$/.test(x);
 if(!request||!safeId(request.id)||!hash(request.manifest_sha256)||!date(now)||!date(request.expires_at)||!["publish","schedule","spend","delete","technical_review"].includes(request.action)||!Array.isArray(request.required_gates)||!request.required_gates.length||new Set(request.required_gates).size!==request.required_gates.length||request.required_gates.some(x=>!safeId(x)))return hold("INVALID_REQUEST");
 if(Date.parse(now)>=Date.parse(request.expires_at))return hold("EXPIRED");
 if(!Array.isArray(decisions))return hold("INVALID_DECISIONS");
 const relevant=decisions.filter(d=>d&&d.request_id===request.id);
 const ids=new Set(),latest={};
 for(const d of relevant){
  if(!safeId(d.id)||ids.has(d.id)||!["GPT","Muse","Gianluca"].includes(d.actor)||!["approve","reject","revoke","hold"].includes(d.decision)||!hash(d.manifest_sha256)||!date(d.at)||Date.parse(d.at)>Date.parse(now)||!safeId(d.evidence_ref))return hold("INVALID_DECISION");
  ids.add(d.id);
  if(d.manifest_sha256!==request.manifest_sha256)continue;
  const prior=latest[d.actor];if(prior&&Date.parse(prior.at)===Date.parse(d.at))return hold("AMBIGUOUS_DECISION_ORDER");
  if(!prior||Date.parse(d.at)>Date.parse(prior.at))latest[d.actor]=d;
 }
 for(const actor of ["GPT","Muse","Gianluca"]){if(latest[actor]&&latest[actor].decision!=="approve")return hold("REJECTED_OR_REVOKED_"+actor);}
 for(const actor of ["GPT","Muse"]){const d=latest[actor];if(!d)return hold("MISSING_REVIEW_"+actor);if(d.scope!=="technical"||!Array.isArray(d.gates)||d.gates.some(g=>!safeId(g)))return hold("INVALID_REVIEW_SCOPE");}
 const gates=new Set([...latest.GPT.gates,...latest.Muse.gates]);if(request.required_gates.some(g=>!gates.has(g)))return hold("GATES_OPEN");
 if(request.action==="technical_review")return {status:"TECHNICAL_REVIEW_COMPLETE",publication_authorized:false,spend_authorized:false};
 const owner=latest.Gianluca;if(!owner||owner.scope!==request.action)return hold("MISSING_EXACT_OWNER_APPROVAL");
 if(Date.parse(owner.at)<Math.max(Date.parse(latest.GPT.at),Date.parse(latest.Muse.at)))return hold("OWNER_APPROVAL_PRECEDES_FINAL_REVIEWS");
 return {status:"EVIDENCE_REQUIRES_INDEPENDENT_VERIFICATION",publication_authorized:false,spend_authorized:false,reason:"Actor labels and evidence references are not authenticated; verify private original owner decision, exact manifest, live gates and independent execution policy."};
}

function tests(){
 let n=0; const ok=(v)=>{if(!v)throw new Error("failed assertion "+(n+1));n++};
 const h="a".repeat(64), h2="b".repeat(64), now="2026-12-10T21:00:00+01:00";
 const r={id:"synthetic-01",manifest_sha256:h,action:"schedule",expires_at:"2026-12-11T00:00:00+01:00",required_gates:["rights","qa"]};
 const a={id:"gpt-01",request_id:r.id,manifest_sha256:h,actor:"GPT",scope:"technical",decision:"approve",gates:["qa"],at:"2026-12-10T20:40:00+01:00",evidence_ref:"synthetic-gpt"};
 const b={...a,id:"muse-01",actor:"Muse",gates:["rights"],at:"2026-12-10T20:41:00+01:00",evidence_ref:"synthetic-muse"};
 const c={...a,id:"owner-01",actor:"Gianluca",scope:"schedule",at:"2026-12-10T20:42:00+01:00",evidence_ref:"synthetic-owner"};
 const f=(d,q=r,t=now)=>assess(q,d,t);
 ok(f([]).reason==="MISSING_REVIEW_GPT");
 ok(f([a]).reason==="MISSING_REVIEW_Muse");
 ok(f([a,b]).reason==="MISSING_EXACT_OWNER_APPROVAL");
 ok(f([a,b,c]).status==="EVIDENCE_REQUIRES_INDEPENDENT_VERIFICATION");
 ok(f([a,b,c]).publication_authorized===false);
 ok(f([a,b,c]).spend_authorized===false);
 ok(f([a,b,c],{...r,manifest_sha256:h2}).status==="HOLD");
 ok(f([a,b,c],{...r,action:"publish"}).reason==="MISSING_EXACT_OWNER_APPROVAL");
 ok(f([a,b,c],{...r,action:"spend"}).reason==="MISSING_EXACT_OWNER_APPROVAL");
 ok(f([a,b,c],r,r.expires_at).reason==="EXPIRED");
 ok(f([a,b,c,{...c,id:"owner-02",decision:"revoke",at:"2026-12-10T20:43:00+01:00"}]).reason==="REJECTED_OR_REVOKED_Gianluca");
 ok(f([a,b,c,{...b,id:"muse-02",decision:"reject",at:"2026-12-10T20:43:00+01:00"}]).reason==="REJECTED_OR_REVOKED_Muse");
 ok(f([a,b,c,{...a,id:"gpt-02",decision:"hold",at:"2026-12-10T20:43:00+01:00"}]).reason==="REJECTED_OR_REVOKED_GPT");
 ok(f([a,{...b,gates:[]},c]).reason==="GATES_OPEN");
 ok(f([a,b,{...c,at:"2026-12-10T20:39:00+01:00"}]).reason==="OWNER_APPROVAL_PRECEDES_FINAL_REVIEWS");
 ok(f([a,b,c,c]).reason==="INVALID_DECISION");
 ok(f([a,b,c,{...c,id:"owner-02"}]).reason==="AMBIGUOUS_DECISION_ORDER");
 ok(f([a,b,{...c,evidence_ref:"https://private.example"}]).reason==="INVALID_DECISION");
 ok(f([a,b,{...c,at:"2026-12-10T22:00:00+01:00"}]).reason==="INVALID_DECISION");
 ok(f([a,b],{...r,action:"technical_review"}).status==="TECHNICAL_REVIEW_COMPLETE");
 ok(f([a,b],{...r,action:"technical_review"}).publication_authorized===false);
 ok(f([a,b,c],{...r,required_gates:[]}).reason==="INVALID_REQUEST");
 ok(f([a,b,c],{...r,required_gates:["qa","qa"]}).reason==="INVALID_REQUEST");
 ok(f([a,b,c],{...r,manifest_sha256:"not-a-hash"}).reason==="INVALID_REQUEST");
 ok(f([{...a,scope:"publish"},b,c]).reason==="INVALID_REVIEW_SCOPE");
 ok(f([a,b,{...c,scope:"technical"}]).reason==="MISSING_EXACT_OWNER_APPROVAL");
 return n;
}
export {tests};
