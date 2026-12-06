// Read-only private-input diagnostic. Never write raw account metrics into public repository. Historical evidence is not learning or approval.
export function analyzeTimeline(post, nativePosts, timeline){
 const rows=Array.isArray(timeline)?timeline.filter(x=>x&&x.platform==="facebook"&&typeof x.date==="string"&&/^\d{4}-\d{2}-\d{2}$/.test(x.date)):[];const sorted=rows.slice().sort((a,b)=>a.date.localeCompare(b.date));const count=v=>Number.isSafeInteger(v)&&v>=0?v:null;
 if(!sorted.length)return {status:"NO_DATA",automaticActions:false};
 const ids=[...new Set(sorted.map(x=>x.platformPostId))];const match=(Array.isArray(nativePosts)?nativePosts:[]).filter(x=>x.id===ids[0]);
 if(ids.length!==1||typeof ids[0]!=="string"||match.length!==1||new Set(sorted.map(x=>x.date)).size!==sorted.length)return {status:"IDENTITY_OR_DATE_HOLD",automaticActions:false};
 const first=sorted[0],last=sorted[sorted.length-1],r=count(last.reach),f=count(last.follows),views=count(last.views);const mapAvailable=x=>x&&typeof x==="object"&&!Array.isArray(x)&&Object.keys(x).length>0;
 return {status:"OBSERVED_DIAGNOSTIC_ONLY",identity:"EXACT_NATIVE_POST_ID",observedDate:last.date,samples:sorted.length,reach:r,views,reportedFollows:f,lowReach:r===null?null:r<=1,reachUnchanged:sorted.length<2||count(first.reach)===null||r===null?null:sorted.every(x=>count(x.reach)===r),sourceAvailable:!!mapAvailable(last.impressionSources),audienceAvailable:!!mapAvailable(last.audienceTypes),retentionAvailable:!!mapAvailable(last.retentionCurve),attributionVerified:false,learningEligible:false,automaticActions:false};
}

export function selfTest(){
 const n=[{id:"p1"}],p={id:"z1"},a={platform:"facebook",platformPostId:"p1",date:"2026-12-01",reach:1,views:4,follows:0,impressionSources:{},audienceTypes:{},retentionCurve:{"0":1}},b={...a,date:"2026-12-02",views:8,follows:1};
 const v=analyzeTimeline(p,n,[b,a]);const cases=[v.status==="OBSERVED_DIAGNOSTIC_ONLY",v.views===8,v.reportedFollows===1,v.reachUnchanged===true,v.sourceAvailable===false,v.retentionAvailable===true,v.attributionVerified===false,v.learningEligible===false,analyzeTimeline(p,n,[]).status==="NO_DATA",analyzeTimeline(p,[],[a]).status==="IDENTITY_OR_DATE_HOLD",analyzeTimeline(p,n,[a,a]).status==="IDENTITY_OR_DATE_HOLD",analyzeTimeline(p,n,[a,{...b,platformPostId:"p2"}]).status==="IDENTITY_OR_DATE_HOLD",analyzeTimeline(p,n,[a]).reachUnchanged===null,analyzeTimeline(p,n,[{...a,follows:undefined}]).reportedFollows===null,analyzeTimeline(p,n,[{...a,reach:0}]).lowReach===true,analyzeTimeline(p,n,[{...a,reach:-1}]).reach===null,analyzeTimeline(p,n,[a,b]).automaticActions===false];return {passed:cases.filter(Boolean).length,total:cases.length};
}
