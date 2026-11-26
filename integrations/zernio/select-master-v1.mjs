// Select only verified same-edition files. Actual retrieval and media QA happen upstream.
// This does not access any source or publish; all inputs/outputs must stay private.
export function selectMaster(items, {contentId,version}){
  if(!contentId||!version||!Array.isArray(items))throw Error("INVALID_REQUEST");
  const valid=[],rejected=[];
  for(const x of items){
    let reason="";
    if(x.contentId!==contentId||x.version!==version)reason="WRONG_EDITION";
    else if(!["site","github_artifact","drive","library","r2","zip"].includes(x.source))reason="UNKNOWN_SOURCE";
    else if(!/^[a-f0-9]{64}$/i.test(x.sha256||"")||!Number.isSafeInteger(x.bytes)||x.bytes<=0)reason="MISSING_INTEGRITY";
    else if(x.hashVerified!==true||x.fullDecode!==true||x.visualAudioQa!==true||x.rightsVerified!==true||x.publicationAuthorized!==true||x.ownerDefect===true)reason="QA_OR_RIGHTS_BLOCK";
    else if(!Number.isInteger(x.nativeWidth)||!Number.isInteger(x.nativeHeight)||x.nativeWidth<1||x.nativeHeight<1||!Number.isInteger(x.width)||!Number.isInteger(x.height)||x.width<1||x.height<1||!Number.isFinite(x.durationSeconds)||x.durationSeconds<=0||!Number.isFinite(x.generationLoss)||x.generationLoss<0||!Number.isFinite(x.videoBitrate)||x.videoBitrate<=0)reason="MISSING_MEASURED_QUALITY";
    else if(x.preview===true||x.watermark===true||x.incomplete===true)reason="NOT_FINAL";
    if(reason)rejected.push({source:x.source,reason});else valid.push(x);
  }
  // Verified native detail, not nominal upscaled resolution; fewer encode generations
  // win within the same native resolution. Bitrate only breaks ties for same codec.
  const pixels=x=>Math.min(x.nativeWidth*x.nativeHeight,x.width*x.height);
  valid.sort((a,b)=>pixels(b)-pixels(a)||a.generationLoss-b.generationLoss||(a.codec===b.codec?b.videoBitrate-a.videoBitrate:0));
  return {mode:"VERIFIED_MANIFEST_SELECTION_ONLY",selected:valid[0]??null,rejected,alternatives:valid.slice(1).map(x=>({source:x.source,sha256:x.sha256}))};
}
