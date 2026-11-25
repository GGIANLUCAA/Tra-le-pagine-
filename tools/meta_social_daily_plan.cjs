// Read-only dry-run planner. No API, network, persistence, scheduling or publication.
// Input day must be supplied in Europe/Rome; ledger and page health must be independently verified.
// Candidate ordering is editorial input, not a claim about Meta ranking.
function planDay(input, evaluateCandidate) {
  const blocked = reason => ({mode:"OFFLINE_DRY_RUN_ONLY",state:"BLOCKED",reason,planned:[]});
  if (!input || typeof input !== "object" || !/^\d+$/.test(input.page_id || "")) return blocked("invalid_page");
  if (!Number.isInteger(input.limit) || input.limit < 1 || input.limit > 3) return blocked("invalid_daily_limit");
  if (input.paused !== false || input.page_health !== "VERIFIED_OK") return blocked("paused_or_page_health_unverified");
  const day = input.day;
  const validDay = d => typeof d === "string" && /^\d{4}-\d{2}-\d{2}$/.test(d) && !isNaN(Date.parse(d)) && new Date(d).toISOString().slice(0,10) === d;
  if (!validDay(day)) return blocked("invalid_rome_day");
  const ledger = input.ledger;
  if (!ledger || ledger.complete !== true || !Array.isArray(ledger.entries) || !Array.isArray(input.candidates)) return blocked("missing_input_or_ledger");
  const active = ["published","scheduled","in_flight","uncertain"];
  const known = [...active,"cancelled","failed_confirmed"];
  for (const e of ledger.entries) {
    if (!e || typeof e.page_id !== "string" || !/^\d+$/.test(e.page_id) || typeof e.work_id !== "string" || !e.work_id.trim() || !/^[a-f0-9]{64}$/.test(e.sha256 || "") || !known.includes(e.status) || !validDay(e.rome_day)) return blocked("invalid_ledger_entry");
  }
  const pageEntries = ledger.entries.filter(e => e.page_id === input.page_id);
  if (pageEntries.some(e => ["in_flight","uncertain"].includes(e.status))) return blocked("unresolved_meta_operation");
  const used = pageEntries.filter(e => e.rome_day === day && active.includes(e.status)).length;
  const remaining = Math.max(0,input.limit-used);
  const planned = [], rejected = [];
  const simulated = {complete:true,entries:ledger.entries.slice()};
  for (const c of input.candidates) {
    if (planned.length >= remaining) break;
    if (!c || c.page_id !== input.page_id) { rejected.push({reason:"wrong_page"}); continue; }
    let check;
    try { check = evaluateCandidate(c,simulated); } catch { return blocked("candidate_validation_error"); }
    if (!check || check.eligible !== true) { rejected.push({reason:"candidate_blocked",errors:check?.errors || []}); continue; }
    planned.push({key:c.key,work_id:c.work_id,sha256:c.sha256,variant:c.variant,rome_day:day});
    simulated.entries.push({page_id:input.page_id,work_id:c.work_id,sha256:c.sha256,status:"scheduled",rome_day:day});
  }
  return {mode:"OFFLINE_DRY_RUN_ONLY",state:"PLANNED_NOT_SCHEDULED",rome_day:day,already_used:used,remaining_before_plan:remaining,planned,rejected};
}
const {evaluateCandidate}=require('./meta_social_candidate_gate.cjs');
module.exports={planDay:input=>planDay(input,evaluateCandidate),planDayWithGate:planDay};
