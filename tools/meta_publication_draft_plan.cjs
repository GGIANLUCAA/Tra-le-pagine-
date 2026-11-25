// Offline request builder. No network, no token access, no public publishing.
// Preconditions are assertions from independently verified sources, not evidence themselves.
function buildPublicationPlan(input) {
  const fail = reason => ({state:"BLOCKED",reason,requests:[]});
  if (!input || input.page_id !== "1510949542095441") return fail("wrong_page");
  if (input.version !== "v27.0") return fail("version_not_verified");
  if (input.mode !== "DRAFT_PLAN_ONLY") return fail("live_mode_disabled");
  const root = "https://graph.facebook.com/" + input.version + "/" + input.page_id;
  const text = typeof input.message === "string" ? input.message.trim() : "";
  if (!text || text.length > 5000) return fail("invalid_message");
  if (input.format === "text") {
    return {state:"PLANNED_NOT_SENT",requests:[{method:"POST",url:root+"/feed",form:{message:text,published:"false"}}],public:false};
  }
  if (input.format !== "reel") return fail("unsupported_format");
  if (input.candidate_gate_pass !== true || input.ledger_reconciled !== true || input.media_verified !== true) return fail("missing_gates");
  if (typeof input.key !== "string" || !/^[^/\\\u0000-\u001f]+\.mp4$/i.test(input.key)) return fail("invalid_media");
  if (!["required","not_required"].includes(input.ai_disclosure)) return fail("ai_disclosure_unknown");
  if (input.ai_disclosure === "required" && input.ai_disclosure_supported !== true) return fail("ai_disclosure_route_unverified");
  return {state:"PLANNED_NOT_SENT",public:false,requests:[
    {method:"POST",url:root+"/video_reels",form:{upload_phase:"start"}},
    {stage:"UPLOAD",requires:"validated Meta upload URL and video ID from start; upload implementation pending"},
    {method:"POST",url:root+"/video_reels",requires:"confirmed successful upload and persisted video ID",form:{upload_phase:"finish",video_state:"DRAFT",description:text,is_ai_generated:input.ai_disclosure==="required"?"true":"false",video_id:"<verified video ID>"}}
  ]};
}
module.exports={buildPublicationPlan};
