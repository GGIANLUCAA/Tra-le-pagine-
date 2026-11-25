// Offline candidate gate; never fetches, validates evidence authenticity or publishes.
// The caller must independently verify all evidence and ledger completeness.
function evaluateCandidate(candidate, ledger) {
  const errors = [];
  const nonempty = v => typeof v === "string" && v.trim().length > 0;
  if (!candidate || typeof candidate !== "object" || Array.isArray(candidate)) return {eligible:false,errors:["candidate_missing"]};
  const c = candidate;
  if (!ledger || ledger.complete !== true || !Array.isArray(ledger.entries)) errors.push("ledger_missing_or_unverified");
  const hash = typeof c.sha256 === "string" && /^[a-f0-9]{64}$/.test(c.sha256);
  if (!hash) errors.push("invalid_sha256");
  if (!nonempty(c.work_id) || !nonempty(c.variant)) errors.push("missing_work_or_variant");
  if (!nonempty(c.page_id) || !/^[0-9]+$/.test(c.page_id)) errors.push("invalid_page_id");
  if (c.available !== true || c.hidden !== false || c.tombstoned !== false) errors.push("visibility_not_verified");
  if (!nonempty(c.key) || !/^[^/\\\u0000-\u001f]+\.mp4$/i.test(c.key) || !nonempty(c.media_url) ||
      c.media_url !== "https://video-library-studio.600led.workers.dev/media/" + encodeURIComponent(c.key)) errors.push("invalid_canonical_media");
  if (!nonempty(c.facebook_text) || c.facebook_text.trim().length < 25 || /^(da verificare|placeholder|todo|test\b)/i.test(c.facebook_text.trim())) errors.push("facebook_text_missing_or_placeholder");
  const reviews = ["technical_qa","artistic_review","commercial_image_rights","commercial_music_rights","social_authorization","nudity_policy","originality_review","ai_disclosure_review"];
  for (const name of reviews) {
    const review = c.reviews && c.reviews[name];
    if (!review || review.status !== "PASS" || !nonempty(review.evidence_ref)) errors.push(name + "_unverified");
  }
  if (!["required","not_required"].includes(c.ai_disclosure)) errors.push("ai_disclosure_undecided");
  if (c.ai_disclosure === "required" && c.ai_disclosure_supported !== true) errors.push("ai_disclosure_route_unverified");
  if (ledger && Array.isArray(ledger.entries)) {
    for (const e of ledger.entries) {
      if (!e || !nonempty(e.page_id) || !nonempty(e.work_id) || !/^[a-f0-9]{64}$/.test(e.sha256 || "") ||
          !["published","scheduled","in_flight","uncertain","cancelled","failed_confirmed"].includes(e.status)) {
        errors.push("ledger_invalid_entry"); continue;
      }
      if (e.page_id === c.page_id && ["published","scheduled","in_flight","uncertain"].includes(e.status) &&
          (e.sha256 === c.sha256 || e.work_id === c.work_id)) errors.push("duplicate_or_unresolved_publication");
    }
  }
  return {eligible:errors.length === 0,errors:[...new Set(errors)],mode:"OFFLINE_DRY_RUN_ONLY"};
}
module.exports = {evaluateCandidate};
