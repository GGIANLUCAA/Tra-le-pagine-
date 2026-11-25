const {evaluateCandidate} = require('../tools/meta_social_candidate_gate.cjs');
function runTests(evaluateCandidate) {
  const assert=(condition,name)=>{if(!condition)throw new Error(name); passed.push(name)};
  const passed=[];
  const reviews=Object.fromEntries(["technical_qa","artistic_review","commercial_image_rights","commercial_music_rights","social_authorization","nudity_policy","originality_review","ai_disclosure_review"].map(x=>[x,{status:"PASS",evidence_ref:"synthetic-test-reference"}]));
  const c={page_id:"123",work_id:"fixture-work",variant:"Critico",sha256:"a".repeat(64),available:true,hidden:false,tombstoned:false,key:"fixture.mp4",media_url:"https://video-library-studio.600led.workers.dev/media/fixture.mp4",facebook_text:"Testo editoriale sintetico per la prova offline.",reviews,ai_disclosure:"not_required"};
  const ledger={complete:true,entries:[]};
  assert(evaluateCandidate(c,ledger).eligible,"valid synthetic fixture");
  for (const name of Object.keys(reviews)) {
    const copy={...c,reviews:{...reviews,[name]:undefined}};
    assert(!evaluateCandidate(copy,ledger).eligible,"missing "+name);
  }
  assert(!evaluateCandidate({...c,hidden:true},ledger).eligible,"hidden");
  assert(!evaluateCandidate({...c,tombstoned:true},ledger).eligible,"tombstoned");
  assert(!evaluateCandidate({...c,available:undefined},ledger).eligible,"unknown availability");
  assert(!evaluateCandidate({...c,media_url:"https://evil.example/fixture.mp4"},ledger).eligible,"foreign media host");
  assert(!evaluateCandidate({...c,media_url:c.media_url+"?token=secret"},ledger).eligible,"query token forbidden");
  assert(!evaluateCandidate({...c,sha256:"bad"},ledger).eligible,"invalid hash");
  assert(!evaluateCandidate({...c,facebook_text:"Da verificare"},ledger).eligible,"placeholder caption");
  assert(!evaluateCandidate(c,undefined).eligible,"missing ledger");
  assert(!evaluateCandidate(c,{complete:false,entries:[]}).eligible,"incomplete ledger");
  assert(!evaluateCandidate(c,{complete:true,entries:[{}]}).eligible,"malformed ledger");
  for(const status of ["published","scheduled","in_flight","uncertain"]){
    assert(!evaluateCandidate(c,{complete:true,entries:[{page_id:c.page_id,work_id:"another",sha256:c.sha256,status}]}).eligible,"same bytes "+status);
    assert(!evaluateCandidate(c,{complete:true,entries:[{page_id:c.page_id,work_id:c.work_id,sha256:"b".repeat(64),status}]}).eligible,"same work "+status);
  }
  assert(!evaluateCandidate({...c,ai_disclosure:"required"},ledger).eligible,"required AI disclosure missing route");
  assert(evaluateCandidate({...c,ai_disclosure:"required",ai_disclosure_supported:true},ledger).eligible,"declared AI route fixture");
  assert(!evaluateCandidate({...c,ai_disclosure:"unknown"},ledger).eligible,"unknown AI disclosure");
  return passed;
}
const passed = runTests(evaluateCandidate);
console.log(`${passed.length} offline fixture tests passed`);
