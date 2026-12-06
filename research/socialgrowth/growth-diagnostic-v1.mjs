// Research-only pure diagnostic; pass private inputs locally, never persist them in public GitHub.
export function growthDiagnostic(m){
 const valid=x=>typeof x==="number"&&Number.isFinite(x)&&x>=0;
 const ratio=(n,d)=>valid(n)&&valid(d)&&d>0?n/d:null;
 const flags=[];
 if(m.recommendationStatus!=="eligible")flags.push("VERIFY_RECOMMENDATION_STATUS");
 if(!valid(m.nonFollowerReach))flags.push("NONFOLLOWER_REACH_MISSING");
 if(!valid(m.pageViews))flags.push("PAGE_VISITS_MISSING");
 if(!valid(m.followsGained))flags.push("FOLLOW_GAIN_MISSING");
 if(valid(m.reach)&&m.reach<100)flags.push("LOW_EXPOSURE_EXPLORATORY");
 if(valid(m.pageViews)&&m.pageViews<30)flags.push("LOW_VISIT_SAMPLE");
 return {flags,visitPer1000ContentViews:ratio(m.pageViews,m.mediaViews)===null?null:1000*ratio(m.pageViews,m.mediaViews),gainsPer1000ContentViews:ratio(m.followsGained,m.mediaViews)===null?null:1000*ratio(m.followsGained,m.mediaViews),note:"Aggregate ratios, not attributed conversion. Thresholds are internal diagnostic heuristics, not Meta requirements.",automaticActions:false};
}

export function selfTest(){const c=[growthDiagnostic({}).visitPer1000ContentViews===null,growthDiagnostic({pageViews:0,mediaViews:100}).visitPer1000ContentViews===0,growthDiagnostic({pageViews:10,mediaViews:0}).visitPer1000ContentViews===null,growthDiagnostic({pageViews:10,mediaViews:100}).visitPer1000ContentViews===100,growthDiagnostic({followsGained:0,mediaViews:100}).gainsPer1000ContentViews===0,growthDiagnostic({followsGained:undefined,mediaViews:100}).gainsPer1000ContentViews===null,growthDiagnostic({reach:85}).flags.includes("LOW_EXPOSURE_EXPLORATORY"),growthDiagnostic({recommendationStatus:"eligible"}).flags.indexOf("VERIFY_RECOMMENDATION_STATUS")===-1,growthDiagnostic({mediaViews:Infinity,pageViews:10}).visitPer1000ContentViews===null,growthDiagnostic({}).automaticActions===false];return {passed:c.filter(Boolean).length,total:c.length}}
