// Original isolated research adapter; no external package code or network calls.
// Inspired by public project audit; historical analysis only. Not a production gate.
export function parseCount(v, locale="en") {
  if(v===null||v===undefined||v==="")return null;
  if(typeof v==="number")return Number.isSafeInteger(v)&&v>=0?v:null;
  if(typeof v!=="string"||!["en","it"].includes(locale))return null;
  const s=v.trim().toLowerCase(), m=s.match(/^([0-9][0-9.,]*)([kmb])?$/);
  if(!m)return null;
  let n=m[1], decimal=locale==="it"?",":".", sep=locale==="it"?".":",";
  const parts=n.split(decimal);if(parts.length>2)return null;
  const int=parts[0], frac=parts[1];
  if(frac!==undefined&&(!m[2]||!/^\d+$/.test(frac)))return null;
  const chunks=int.split(sep);if(chunks.length>1&&(!/^\d{1,3}$/.test(chunks[0])||chunks.slice(1).some(x=>!/^\d{3}$/.test(x))))return null;
  if(chunks.some(x=>!/^\d+$/.test(x)))return null;
  let result=Number(chunks.join("")+(frac===undefined?"":"."+frac))*({k:1000,m:1000000,b:1000000000}[m[2]]||1);
  return Number.isFinite(result)&&result>=0&&Number.isSafeInteger(Math.round(result))&&Math.abs(result-Math.round(result))<1e-6?Math.round(result):null;
}

export function facebookIdentity(url) {
  if(typeof url!=="string")return null;
  const m=url.trim().match(/^https?:\/\/(?:www\.|m\.|mobile\.|web\.)?(?:facebook\.com|fb\.com)(\/[^?#]*)?(?:\?([^#]*))?(?:#.*)?$/i);if(!m)return null;
  const p=(m[1]||"/").split("/").filter(Boolean), query=m[2]||"", get=k=>{const x=query.match(new RegExp("(?:^|&)"+k+"=([0-9]+)(?:&|$)"));return x?.[1]||null;}, id=x=>typeof x==="string"&&/^\d+$/.test(x);
  if(p.length===2&&p[0]==="reel"&&id(p[1]))return {kind:"reel",id:p[1]};
  if(p.length===1&&p[0]==="watch"&&get("v"))return {kind:"video",id:get("v")};
  if((p.length===3||p.length===4)&&p[1]==="videos"&&id(p.at(-1)))return {kind:"video",id:p.at(-1)};
  if((p.length===3||p.length===4)&&p[1]==="posts"&&id(p.at(-1)))return {kind:"post",id:p.at(-1)};
  if(p.length===1&&["permalink.php","story.php"].includes(p[0])&&get("story_fbid"))return {kind:"post",id:get("story_fbid")};
  return null; // No guessed IDs for opaque share URLs or post/video equivalence.
}

export function rankArchive(data) {
  if(data?.schema!==1||!Array.isArray(data.reels)||!data.source_runs?.reels?.observed_at)throw Error("untraceable source");
  const stamp=data.source_runs.reels.observed_at, now=Date.parse(stamp);if(!Number.isFinite(now)||!/(Z|[+-]\d\d:\d\d)$/.test(stamp))throw Error("invalid observation");
  const ids=new Set(), groups={};
  for(const x of data.reels){if(typeof x.id!=="string"||!/^\d+$/.test(x.id)||ids.has(x.id))throw Error("duplicate or invalid ID");ids.add(x.id);
    const plays=parseCount(x.plays), pub=Date.parse(x.published_at);if(plays===null||!Number.isFinite(pub)||!/(Z|[+-]\d\d:\d\d)$/.test(x.published_at)||pub>now)throw Error("invalid record");
    const age=(now-pub)/86400000, band=age<7?"0-6":age<30?"7-29":age<90?"30-89":"90+";
    (groups[band]??=[]).push({id:x.id,plays,ageDays:age});
  }
  const cohorts=Object.entries(groups).map(([age,rows])=>{const s=rows.map(x=>x.plays).sort((a,b)=>a-b),mid=(s[Math.floor((s.length-1)/2)]+s[Math.floor(s.length/2)])/2;
    const ranked=rows.map(x=>({...x,ratio:mid>0?x.plays/mid:null,label:mid<=0||rows.length<5?"INSUFFICIENT":x.plays>=3*mid?"HIGH":x.plays<mid/2?"LOW":"MID"}));
    return {age,n:rows.length,median:mid,high:ranked.filter(x=>x.label==="HIGH").length,low:ranked.filter(x=>x.label==="LOW").length,rows:ranked};
  });
  return {status:"HISTORICAL_HYPOTHESES_ONLY",cohorts,total:ids.size};
}

export function assessReview(item){
  const frames=item?.frames;
  const valid=Array.isArray(frames)&&[0,1,3,7].every(t=>frames.some(f=>typeof f.time==="number"&&Math.abs(f.time-t)<=0.25&&/^[a-f0-9]{64}$/i.test(f.sha256||"")));
  const source=typeof item?.media_sha256==="string"&&/^[a-f0-9]{64}$/i.test(item.media_sha256)&&typeof item.review_ref==="string"&&item.review_ref.trim().length>0;
  return {visualEvidence:valid&&source?"FRAME_REFERENCES_PRESENT_NOT_VERIFIED":"UNWATCHED",fullPlaybackVerified:false,retentionObserved:false,automaticApproval:false};
}

export function selfTest(){
 const cases=[
 ["missing",parseCount(undefined)===null],["zero",parseCount(0)===0],["abbreviation",parseCount("9.4M")===9400000],["italian",parseCount("9,4M","it")===9400000],["grouping",parseCount("4,800")===4800],["italian grouping",parseCount("4.800","it")===4800],["bad grouping",parseCount("4,80")===null],["NaN",parseCount(NaN)===null],["Infinity",parseCount(Infinity)===null],["negative",parseCount(-1)===null],["boolean",parseCount(true)===null],["fraction",parseCount(1.5)===null],["reel",facebookIdentity("https://www.facebook.com/reel/2077653303117332/")?.id==="2077653303117332"],["slug video",facebookIdentity("https://facebook.com/thenationalgallery/videos/you-turn-a-corner/1092871879598348")?.id==="1092871879598348"],["watch",facebookIdentity("https://facebook.com/watch/?v=123")?.kind==="video"],["post distinct",facebookIdentity("https://facebook.com/page/posts/123")?.kind==="post"],["opaque share",facebookIdentity("https://facebook.com/share/r/abc/")===null],["fake host",facebookIdentity("https://facebook.com.evil.example/reel/123")===null],["unwatched",assessReview({}).visualEvidence==="UNWATCHED"],["no approval",assessReview({}).automaticApproval===false],["frame only not full playback",assessReview({frames:[0,1,3,7].map(time=>({time,sha256:"a".repeat(64)})),media_sha256:"b".repeat(64),review_ref:"sample"}).fullPlaybackVerified===false]];
 const data={schema:1,source_runs:{reels:{observed_at:"2026-12-01T00:00:00Z"}},reels:[1,2,3,4,5].map((x,i)=>({id:String(i),plays:x,published_at:"2026-11-15T00:00:00Z"}))};
 cases.push(["archive valid",rankArchive(data).total===5]);try{rankArchive({...data,reels:[data.reels[0],data.reels[0]]});cases.push(["duplicate reject",false])}catch{cases.push(["duplicate reject",true])}
 try{rankArchive({...data,reels:[{...data.reels[0],published_at:"2026-12-02T00:00:00Z"}]});cases.push(["future reject",false])}catch{cases.push(["future reject",true])}
 return {passed:cases.filter(x=>x[1]).length,total:cases.length,failed:cases.filter(x=>!x[1]).map(x=>x[0])};
}
