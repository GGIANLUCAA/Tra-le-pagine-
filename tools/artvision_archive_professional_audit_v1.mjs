// Read-only audit inventory. Does not publish or modify media.
import fs from 'node:fs';
import {pathToFileURL} from 'node:url';
export function buildAudit(catalog,audit){
 const dimensions={art:12,direction:14,hook:12,voice:12,story:10,audio:9,ending:9,cover:8,subtitles:5,mobile:5,benchmark:4};
 const checks=Object.keys(dimensions);
 const history=new Map(audit.items.filter(x=>x.key).map(x=>[x.key,x]));
 const items=catalog.items.map(x=>{
 const label=[x.key,x.title,x.category].join(" ");
 const critical=/critico|critica d.arte|racconto critico/i.test(label);
 const cinema=/cinema|solo visione/i.test(label);
 const related=x.project==="ArtVision"||critical||/artvision/i.test(label)||(/reel|museum|gacrux/i.test(label)&&!!x.artist);
 const format=critical?"CRITICO_CANDIDATE":cinema&&related?"CINEMA_CANDIDATE":related?"ART_FORMAT_UNCONFIRMED":"OTHER";
 const h=history.get(x.key);const z=h?.recovery_audit;const t=z?.technical;
 const historical=!!(t&&z.bytes===x.size&&z.catalog_bytes_match);
 let issues=[];
 if(!x.available)issues.push("FILE_UNAVAILABLE");
 if(!x.cover)issues.push("COVER_NOT_IN_CATALOG");
 if(!x.description)issues.push("DESCRIPTION_NOT_IN_CATALOG");
 if(critical&&/qwen|edge.?tts|gtts|espeak|piper/i.test(label))issues.push("SUSPECT_UNAPPROVED_PROVIDER_FILENAME_ONLY");
 if(critical)issues.push("VOICE_PROVENANCE_AND_NATURALNESS_PENDING");
 if(historical){if(t.audio_present===false)issues.push("HISTORICAL_AUDIO_MISSING");if(t.lufs<-20)issues.push("HISTORICAL_LOW_LOUDNESS_LISTEN");if(t.peak>0)issues.push("HISTORICAL_POSITIVE_TRUE_PEAK");if(t.opening_quiet_seconds>=3)issues.push("HISTORICAL_QUIET_OPENING_REVIEW")}
 const review=Object.fromEntries(checks.map(k=>[k,{state:"UNVERIFIED",score:null}]));
 return {key:x.key,title:x.title||x.name||x.key,work_id:x.work_id||null,format,scope:related?"ART_REVIEW":"OTHER_OR_UNCLASSIFIED",available:!!x.available,hidden:!!x.hidden,seconds:x.duration??null,bytes:x.size??null,player:x.available?"https://video-library-studio.600led.workers.dev/watch/"+encodeURIComponent(x.key):null,cover:x.cover?"https://video-library-studio.600led.workers.dev"+x.cover:null,history:historical?{sha256:z.sha256,run:z.run_id,lufs:t.lufs,peak:t.peak,audio_present:t.audio_present,opening_quiet_seconds:t.opening_quiet_seconds,full_decode:t.full_decode,identity:"historical_bytes_match_not_current_hash"}:null,publication_history:h?.publication||null,review,issues,score:null,verified_weight:0,decision:"AUDIT_PENDING",release:"HOLD",priority:related?(issues.some(s=>/UNAPPROVED|MISSING|POSITIVE_TRUE_PEAK/.test(s))?"P1":critical?"P2":"P3"):"UNCLASSIFIED"};
 });
 return {schema:"artvision-archive-professional-review-v1",catalog_checked_at:catalog.checked_at,history_date:audit.date,dimensions,summary:{catalog:items.length,available:items.filter(x=>x.available).length,art_candidates:items.filter(x=>x.scope==="ART_REVIEW").length,critico_candidates:items.filter(x=>x.format==="CRITICO_CANDIDATE").length,visible_available_critico:items.filter(x=>x.format==="CRITICO_CANDIDATE"&&x.available&&!x.hidden).length,historical_audio_art:items.filter(x=>x.scope==="ART_REVIEW"&&x.history?.audio_present).length,art_missing_cover_catalog:items.filter(x=>x.scope==="ART_REVIEW"&&!x.cover).length,art_missing_description_catalog:items.filter(x=>x.scope==="ART_REVIEW"&&x.issues.includes("DESCRIPTION_NOT_IN_CATALOG")).length,art_p1:items.filter(x=>x.scope==="ART_REVIEW"&&x.priority==="P1").length,fully_reviewed:0,release_ready:0},items};
}
export function assessReview(row,dimensions){
 const gates=["identity","format_confirmed","authenticity","rights","technical","full_av_review","owner_approval","publication_duplicate_check","facebook_package_verified"];
 const format=row.confirmed_format;
 if(format==="CRITICO")gates.push("voice_authorized","voice_natural","subtitles_verified");
 const allowedNA=format==="CINEMA"?new Set(["voice","story","subtitles"]):new Set();
 const hasEvidence=x=>Array.isArray(x?.evidence)&&x.evidence.some(e=>typeof e==="string"&&e.trim().length>0);
 const applicable=Object.entries(dimensions).filter(([k])=>!(allowedNA.has(k)&&row.review?.[k]?.state==="NOT_APPLICABLE"&&hasEvidence(row.review[k])));
 const valid=applicable.filter(([k])=>row.review?.[k]?.state==="VERIFIED"&&Number.isFinite(row.review[k].score)&&row.review[k].score>=0&&row.review[k].score<=100&&hasEvidence(row.review[k]));
 const total=applicable.reduce((s,[,w])=>s+w,0),weight=valid.reduce((s,[,w])=>s+w,0);
 const score=weight===total&&total>0?Math.round(valid.reduce((s,[k,w])=>s+row.review[k].score*w,0)/total*10)/10:null;
 const blocked=gates.filter(k=>row.gates?.[k]?.state!=="PASS"||!hasEvidence(row.gates[k]));
 if(!["CRITICO","CINEMA","OTHER_ART_FORMAT"].includes(format))blocked.push("format_unresolved");
 if(row.format==="CRITICO_CANDIDATE"&&format!=="CRITICO"&&!hasEvidence(row.format_override))blocked.push("critico_reclassification_unproven");
 if(row.available!==true||row.hidden===true)blocked.push("media_not_available_for_review");
 return {score,verified_weight:weight,applicable_weight:total,coverage_pct:total?Math.round(100*weight/total):0,blocked,release:score!==null&&score>=85&&!blocked.length?"ELIGIBLE_FOR_SEPARATE_RELEASE_REVIEW":"HOLD"};
}
if(process.argv[1] && import.meta.url===pathToFileURL(process.argv[1]).href){
const [catalog='data/archivio-generale/catalogo_sito.json',history='research/artvision-top30-audit-20261201.json',out]=process.argv.slice(2);
const report=buildAudit(JSON.parse(fs.readFileSync(catalog,'utf8')),JSON.parse(fs.readFileSync(history,'utf8')));
if(out)fs.writeFileSync(out,JSON.stringify(report,null,2)+'\n',{flag:'wx'});
console.log(JSON.stringify(report.summary,null,2));
}
