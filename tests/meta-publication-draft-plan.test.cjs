const {buildPublicationPlan}=require('../tools/meta_publication_draft_plan.cjs');
function test(build) {
  const b={page_id:"1510949542095441",version:"v27.0",mode:"DRAFT_PLAN_ONLY",format:"text",message:"Ciao mondo"};
  const r={...b,format:"reel",key:"example.mp4",candidate_gate_pass:true,ledger_reconciled:true,media_verified:true,ai_disclosure:"required",ai_disclosure_supported:true};
  const cases=[
  [build(b).requests[0].form.published==="false","text unpublished"],
  [build(b).public===false,"not public"],
  [build({...b,mode:"LIVE"}).state==="BLOCKED","live disabled"],
  [build({...b,page_id:"999"}).state==="BLOCKED","wrong page"],
  [build({...b,version:"v26.0"}).state==="BLOCKED","wrong version"],
  [build({...b,message:" "}).state==="BLOCKED","empty text"],
  [build({...b,format:"photo"}).state==="BLOCKED","unknown format"],
  [build(r).requests[2].form.video_state==="DRAFT","reel draft only"],
  [build(r).requests[2].form.is_ai_generated==="true","AI declaration"],
  [build({...r,ai_disclosure:"unknown"}).state==="BLOCKED","unknown disclosure"],
  [build({...r,ai_disclosure_supported:false}).state==="BLOCKED","missing AI support"],
  [build({...r,candidate_gate_pass:false}).state==="BLOCKED","missing rights gate"],
  [build({...r,ledger_reconciled:false}).state==="BLOCKED","unreconciled history"],
  [build({...r,media_verified:false}).state==="BLOCKED","missing media QA"],
  [build({...r,key:"../x.mp4"}).state==="BLOCKED","bad key"]
  ];
  for(const [ok,label] of cases)if(!ok)throw new Error(label);
  return cases.length;
}
console.log(test(buildPublicationPlan)+' offline draft plan tests passed');
