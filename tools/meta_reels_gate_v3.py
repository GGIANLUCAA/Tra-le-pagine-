"""Pure policy gate for explicitly authorized Facebook Reel publications.

No HTTP, token, file upload, schedule, delete, or retry side effects.
Inputs must be collected from native Meta readback by the caller, not invented.
A PASS grants only the next phase; it is not evidence that a write occurred.
"""
from datetime import datetime
import re
import math
from tools.meta_reels_prescan_policy_v3 import quarantined_music

PAGE = "1510949542095441"
SHA = re.compile(r"^[0-9a-f]{64}$")
HOLD = "HOLD"
PASS = "PASS"

def result(errors, warnings=()):
    return {"decision": HOLD if errors else PASS, "errors": list(errors), "warnings": list(warnings)}

def timestamp(value):
    if isinstance(value, bool):
        raise ValueError("boolean timestamp")
    if isinstance(value, (int, float)):
        if not math.isfinite(value) or int(value)!=value: raise ValueError('invalid epoch')
        return int(value)
    if isinstance(value, str) and value.isdecimal():
        return int(value)
    d = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    if d.tzinfo is None:
        raise ValueError("timezone required")
    return int(d.timestamp())

# Incident P0 #395: caption checks alone cannot identify the actual audio.
QUARANTINE = re.compile(r"mac[\s\W_]*leod|incompetech|\bUSUAN(?:1100859|1500027|1700033|1100235|1100748|1100238)\b", re.I)

def music_gate(m):
    """Require independent track-level evidence; a PASS does not authenticate it."""
    tracks=m.get("music_tracks")
    if not isinstance(tracks,list) or not tracks:
        return ["MUSIC_TRACK_EVIDENCE_HOLD"]
    errors=[]
    for track in tracks:
        if not isinstance(track,dict):
            errors.append("MUSIC_TRACK_EVIDENCE_HOLD");continue
        for key in ("title","artist","provider","license_ref","quarantine_review_ref","recording_identity_ref"):
            if not isinstance(track.get(key),str) or not track[key].strip():
                errors.append("MUSIC_MISSING_"+key.upper())
        for key in ("source_sha256","stem_sha256"):
            if not SHA.fullmatch(str(track.get(key,""))):
                errors.append("MUSIC_BAD_"+key.upper())
        for key in ("composition_verified","recording_verified","sync_verified",
                    "commercial_verified","monetization_verified","worldwide_verified"):
            if track.get(key) is not True:
                errors.append("MUSIC_MISSING_"+key.upper())
        if track.get("platform")!=m.get("platform") or track.get("quarantine_status")!="CLEAR":
            errors.append("MUSIC_PLATFORM_OR_QUARANTINE_HOLD")
        identity=" ".join(str(track.get(k,"")) for k in ("title","artist","provider","isrc","license_ref","recording_identity_ref"))
        if QUARANTINE.search(identity) or re.search(r"\bcalmant\b",identity,re.I):
            errors.append("QUARANTINED_MUSIC_HOLD")
        # Temporary precaution, not a confirmed claim: the live replacement caption names this track.
        if re.search(r"\bcylinder\s+two\b", str(track.get("title","")),re.I):
            errors.append("INCIDENT_TRACK_IDENTITY_PENDING_HOLD")
    return sorted(set(errors))

def manifest_gate(m, now):
    e=music_gate(m); w=[]
    if m.get("page_id") != PAGE or m.get("platform") != "facebook": e.append("WRONG_DESTINATION")
    for key in ("owner_authorized","editorial_approved","listening_verified","rights_worldwide_commercial_verified",
                "full_decode","audio_present","source_verified","cover_visual_verified","caption_facts_verified",
                "policy_review_verified","ai_disclosure_reviewed","calendar_complete","ledger_complete","lock_acquired"):
        if m.get(key) is not True: e.append("MISSING_"+key.upper())
    for key in ("work_id","version","authorization_ref","listening_ref","rights_evidence_ref","policy_evidence_ref"):
        if not isinstance(m.get(key),str) or not m[key].strip(): e.append("MISSING_"+key.upper())
    for key in ("master_sha256","export_sha256","cover_sha256"):
        if not SHA.fullmatch(str(m.get(key,""))): e.append("BAD_"+key.upper())
    if m.get("format") not in ("cinema","critico","storico","documentario"): e.append("FORMAT_UNKNOWN")
    if m.get("format")=="critico" and m.get("voice_verified") is not True: e.append("VOICE_HOLD")
    if m.get("format")=="critico" or m.get("subtitle_sha256") is not None:
        from tools.meta_reels_captions_v3 import manifest_ok
        if not manifest_ok(m):e.append("SUBTITLE_MANIFEST_HOLD")
    if m.get("ai_disclosure_required") not in (True,False) or type(m.get("ai_disclosure_required")) is not bool: e.append("AI_DECISION_MISSING")
    elif m["ai_disclosure_required"] and m.get("ai_disclosure_supported_and_set") is not True: e.append("AI_DISCLOSURE_HOLD")
    if m.get("privacy")!="EVERYONE" or m.get("organic") is not True: e.append("AUDIENCE_HOLD")
    for key in ("boost","crosspost","custom_targeting"):
        if m.get(key) is not False: e.append("UNAUTHORIZED_"+key.upper())
    if m.get("aspect_ratio")!="9:16": e.append("ASPECT_HOLD")
    if type(m.get("export_bytes")) is not int or m["export_bytes"]<=0: e.append("EXPORT_SIZE_HOLD")
    if type(m.get("matching_public_or_scheduled_count")) is not int or m["matching_public_or_scheduled_count"]!=0: e.append("DUPLICATE_OR_UNKNOWN")
    if type(m.get("unreconciled_session_count")) is not int or m["unreconciled_session_count"]!=0: e.append("SESSION_UNRECONCILED")
    caption=m.get("caption")
    if not isinstance(caption,str) or not caption.strip(): e.append("CAPTION_MISSING")
    else:
        tags=re.findall(r"(?<!\w)#[\w]+",caption)
        if not 3<=len(set(t.casefold() for t in tags))<=5: w.append("HASHTAG_EDITORIAL_REVIEW")
        if m.get("credits_verified") is not True: e.append("CREDITS_HOLD")
        # Active precautionary quarantine: an otherwise valid license is not clearance.
        # Check public credits in addition to the required independent rights dossier.
        if quarantined_music(caption, m.get("music_title"), m.get("music_composer"), m.get("music_source"), m.get("music_isrc")):
            e.append("QUARANTINED_MUSIC_HOLD")
    try:
        if timestamp(m["scheduled_at"])-timestamp(now)<900: e.append("SLOT_TOO_CLOSE")
        if any(abs(timestamp(x)-timestamp(m["scheduled_at"]))<3600 for x in m["occupied_slots"]): e.append("SLOT_OCCUPIED")
    except (ValueError,TypeError,KeyError,OverflowError): e.append("CALENDAR_TIME_UNKNOWN")
    return result(e,w)

def finish_gate(m, original_scan, session, listings):
    """First FINISH only; never refinalize a closed DRAFT.
    Session and listings are independent native readbacks; previous write receipt required.
    """
    e=music_gate(m)
    vid=session.get("id")
    if not isinstance(vid,str) or not vid.isdecimal() or vid==original_scan.get("id"): e.append("SESSION_ID_HOLD")
    if not isinstance(original_scan.get("id"),str) or not original_scan["id"].isdecimal() or original_scan.get("closed_as_draft") is not True or original_scan.get("copyright_no_match") is not True: e.append("PRIVATE_SCAN_HOLD")
    if not SHA.fullmatch(str(m.get("export_sha256",""))) or original_scan.get("sha256")!=m.get("export_sha256") or session.get("uploaded_sha256")!=m.get("export_sha256"): e.append("EXACT_BYTES_HOLD")
    if session.get("owner_page")!=PAGE: e.append("OWNER_HOLD")
    if type(session.get("finish_attempt_count")) is not int or session["finish_attempt_count"]!=0: e.append("FINISH_ALREADY_ATTEMPTED_OR_UNKNOWN")
    if session.get("upload_receipt_verified") is not True: e.append("UPLOAD_RECEIPT_HOLD")
    st=session.get("status") or {}
    up=st.get("uploading_phase") or {}; proc=st.get("processing_phase") or {}; pub=st.get("publishing_phase") or {}; copy=st.get("copyright_check_status") or {}
    if st.get("video_status")!="upload_complete" or up.get("status")!="complete" or proc.get("status")!="not_started" or pub.get("status")!="not_started": e.append("LIFECYCLE_HOLD")
    expected=m.get("export_bytes")
    if type(expected) is not int or expected<=0 or up.get("bytes_transferred")!=expected: e.append("BYTE_COUNT_HOLD")
    if copy.get("status")!="complete" or copy.get("matches_found") is not False: e.append("COPYRIGHT_HOLD")
    if session.get("preferred_cover_verified") is not True or session.get("cover_sha256")!=m.get("cover_sha256"): e.append("COVER_HOLD")
    if session.get("published") not in (True,False) or type(session.get("published")) is not bool: e.append("RAW_FLAG_UNKNOWN")
    if m.get("format")=="critico" or m.get("subtitle_sha256") is not None:
        from tools.meta_reels_captions_v3 import readback_ok
        if not readback_ok(m,vid,session.get("subtitle_proof")):e.append("SUBTITLE_NATIVE_READBACK_HOLD")
    for edge in ("published_posts","scheduled_posts","video_reels"):
        row=listings.get(edge) or {}
        if row.get("complete") is not True or row.get("matching_ids")!=[]: e.append("LISTING_HOLD_"+edge.upper())
    return result(e)

def calendar_gate(expected, rows, complete):
    e=[]
    if complete is not True: e.append("CALENDAR_INCOMPLETE")
    try:
        matches=[x for x in rows if x.get("work_id")==expected["work_id"]]
        if len(matches)!=1: e.append("CALENDAR_NOT_UNIQUE")
        elif not matches[0].get("post_id") or matches[0].get("video_id")!=expected["video_id"] or timestamp(matches[0]["scheduled_at"])!=timestamp(expected["scheduled_at"]): e.append("CALENDAR_MISMATCH")
    except (KeyError,TypeError,ValueError,OverflowError): e.append("CALENDAR_UNKNOWN")
    return result(e)

def media_audio_gate(tech,fmt):
    """Use actual export measurements, not self-reported manifest values."""
    errors=[];warnings=[]
    keys=("lufs","peak","opening_quiet_seconds","longest_quiet_seconds")
    if any(type(tech.get(k)) not in (int,float) or not math.isfinite(tech[k]) for k in keys):
        return result(["AUDIO_MEASUREMENT_HOLD"])
    if tech["peak"]>-1.5:errors.append("EXPORT_AUDIO_PEAK_HOLD")
    if fmt in ("cinema","critico") and tech["lufs"]<-22:
        errors.append("EXPORT_AUDIO_TOO_QUIET_HOLD")
    if fmt in ("cinema","critico") and not -16<=tech["lufs"]<=-14:
        warnings.append("EXPORT_AUDIO_TARGET_REVIEW")
    if tech["opening_quiet_seconds"]>=1.5:warnings.append("OPENING_QUIET_REVIEW")
    if tech["longest_quiet_seconds"]>=3:warnings.append("LONG_QUIET_INTERVAL_REVIEW")
    return result(errors,warnings)

def post_gate(expected, observed):
    e=[]; w=[]
    for key in ("post_id","video_id","caption","title"):
        if not expected.get(key) or observed.get(key)!=expected[key]: e.append("POST_MISMATCH_"+key.upper())
    for key in ("native_published","processing_complete","publishing_complete","copyright_no_match","cover_visual_match","served_full_decode","served_audio_present"):
        if observed.get(key) is not True: e.append("POST_UNVERIFIED_"+key.upper())
    if observed.get("privacy")!="EVERYONE" or observed.get("hidden") is not False or observed.get("expired") is not False: e.append("POST_VISIBILITY_HOLD")
    if type(observed.get("matching_public_posts")) is not int or observed["matching_public_posts"]!=1: e.append("POST_DUPLICATE_OR_UNKNOWN")
    try:
        values=[float(observed["served_lufs"]),float(expected["master_lufs"]),float(observed["served_true_peak"]),float(observed["served_lra"]),float(expected["master_lra"])]
        if not all(math.isfinite(x) for x in values): raise ValueError("nonfinite audio measurement")
        if abs(values[0]-values[1])>2: w.append("POST_AUDIO_LEVEL_REVIEW")
        if float(observed["served_true_peak"])>-1.5: w.append("POST_AUDIO_PEAK_REVIEW")
        if abs(float(observed["served_lra"])-float(expected["master_lra"]))>4: w.append("POST_AUDIO_DYNAMICS_REVIEW")
    except (KeyError,TypeError,ValueError): w.append("POST_AUDIO_MEASUREMENT_UNKNOWN")
    q=observed.get("served_opening_quiet_seconds")
    l=observed.get("served_longest_quiet_seconds")
    if type(q) not in (int,float) or not math.isfinite(q) or type(l) not in (int,float) or not math.isfinite(l):
        w.append("POST_AUDIO_SILENCE_MEASUREMENT_UNKNOWN")
    else:
        if q>=1.5:w.append("POST_OPENING_QUIET_REVIEW")
        if l>=3:w.append("POST_LONG_QUIET_INTERVAL_REVIEW")
    if type(observed.get("served_lufs")) in (int,float) and observed["served_lufs"]<-22:
        w.append("POST_AUDIO_TOO_QUIET_REVIEW")
    restriction=observed.get("music_restriction_status")
    if restriction in ("MUTED","PARTIAL_MUTE","CLAIM","BLOCKED"): e.append("POST_MUSIC_RESTRICTION_HOLD")
    elif restriction!="NO_WARNING_OBSERVED" or not isinstance(observed.get("music_restriction_evidence_ref"),str) or not observed["music_restriction_evidence_ref"].strip(): w.append("POST_MUSIC_RESTRICTION_UNKNOWN")
    for key in ("human_playback_verified","territory_verified","monetization_verified","recommendation_eligibility_verified"):
        if observed.get(key) is not True: w.append(key.upper()+"_PENDING")
    return result(e,w)
