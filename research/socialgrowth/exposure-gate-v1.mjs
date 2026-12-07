// Offline research helper. No API calls or publication. Input identity and counter semantics must be verified upstream. Threshold 100 is exploratory, not a Meta rule. Never commit private metrics.
export function diagnose(input){
 const hold=(reason)=>({status:reason,learningEligible:false,automaticActions:false});
 if(!input||!input.identityVerified||!Array.isArray(input.snapshots)||!input.snapshots.length)return hold("IDENTITY_OR_DATA_HOLD");
 const rows=input.snapshots.slice().sort((a,b)=>a.date.localeCompare(b.date));
 if(rows.some(r=>typeof r.date!=="string"||! /^\d{4}-\d{2}-\d{2}$/.test(r.date))||new Set(rows.map(r=>r.date)).size!==rows.length)return hold("DATE_HOLD");
 const valid=n=>Number.isSafeInteger(n)&&n>=0;const first=rows[0],last=rows.at(-1);
 const reach=valid(last.reach)?last.reach:null,views=valid(last.views)?last.views:null;
 const isMap=x=>x&&typeof x==="object"&&!Array.isArray(x)&&Object.keys(x).length>0;
 const sourceAvailable=!!isMap(last.impressionSources),audienceAvailable=!!isMap(last.audienceTypes);
 const plateau=input.counterSemantics==="cumulative"&&rows.length>=3&&rows.every(r=>valid(r.reach)&&r.reach===reach)&&valid(first.views)&&views!==null&&views>first.views;
 const lowSample=reach===null||reach<100||views===null||views<100;
 return {status:lowSample?"INSUFFICIENT_EXPOSURE_FOR_CREATIVE_JUDGMENT":"OBSERVED_REVIEW_ONLY",reach,views,plateau,sourceAvailable,audienceAvailable,retentionAvailable:!!isMap(last.retentionCurve),trafficAttributionVerified:false,learningEligible:false,automaticActions:false,next:!sourceAvailable||!audienceAvailable?"CHECK_NATIVE_RECOMMENDATION_ELIGIBILITY_AND_NONFOLLOWER_EXPOSURE":"REVIEW_ORGANIC_PAID_AND_AUDIENCE_BREAKDOWN"};
}

export function selfTest(){
 const a={date:"2026-01-01",reach:8,views:10},b={date:"2026-01-02",reach:8,views:12},c={date:"2026-01-03",reach:8,views:16,retentionCurve:{"3":0.5}};
 const i={identityVerified:true,counterSemantics:"cumulative",snapshots:[a,b,c]};
 const x=diagnose(i);const t=[x.plateau,x.status==="INSUFFICIENT_EXPOSURE_FOR_CREATIVE_JUDGMENT",!x.learningEligible,!x.sourceAvailable,x.retentionAvailable,!diagnose({...i,counterSemantics:"unknown"}).plateau,diagnose({...i,identityVerified:false}).status==="IDENTITY_OR_DATA_HOLD",diagnose({...i,snapshots:[a,a]}).status==="DATE_HOLD",diagnose({...i,snapshots:[{...c,reach:undefined}]}).reach===null,diagnose({...i,snapshots:[{...c,reach:100,views:100}]}).status==="OBSERVED_REVIEW_ONLY",!diagnose({...i,snapshots:[{...c,reach:100,views:100}]}).automaticActions];return {passed:t.filter(Boolean).length,total:t.length};
}
