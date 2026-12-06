// Research-only generator. Call only after native guest authorization, independent approval and metadata verification. No I/O, no deployment.
export function eligibleVideo(row, origin, guestAllowed) {
  if(!row||guestAllowed!==true||row.indexApproved!==true||row.rightsApproved!==true||row.releaseVerified!==true||row.hidden!==false||row.deleted!==false||row.reviewOnly!==false)return null;
  if(typeof row.key!=="string"||!/^[\w ().-]{1,190}\.mp4$/i.test(row.key)||row.key.includes(".."))return null;
  if(typeof row.title!=="string"||row.title.trim().length<5||typeof row.description!=="string"||row.description.trim().length<25||/da completare|da verificare|placeholder/i.test(row.title+" "+row.description))return null;
  if(typeof row.uploadDate!=="string"||!/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:\d{2})$/.test(row.uploadDate)||!Number.isFinite(Date.parse(row.uploadDate)))return null;
  if(typeof row.durationSeconds!=="number"||!Number.isFinite(row.durationSeconds)||row.durationSeconds<1||row.durationSeconds>28800)return null;
  if(row.posterVerified!==true||row.mediaVerified!==true||!/^https:\/\/[a-z0-9.-]+$/i.test(origin))return null;
  const key=encodeURIComponent(row.key),stem=encodeURIComponent(row.key.slice(0,-4));
  return {watch:origin+"/watch/"+key,poster:origin+"/cover/"+stem,media:origin+"/media/"+key,title:row.title.trim(),description:row.description.trim(),uploadDate:row.uploadDate,duration:Math.round(row.durationSeconds)};
}

export function escapeMarkup(s){return String(s).replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&apos;"}[c]));}

export function videoHead(v){
 if(!v)return '<meta name="robots" content="noindex">';
 const schema={"@context":"https://schema.org","@type":"VideoObject",name:v.title,description:v.description,thumbnailUrl:[v.poster],uploadDate:v.uploadDate,duration:"PT"+v.duration+"S",contentUrl:v.media};
 const json=JSON.stringify(schema).replace(/</g,"\\u003c").replace(/>/g,"\\u003e").replace(/&/g,"\\u0026");
 return '<link rel="canonical" href="'+escapeMarkup(v.watch)+'"><meta name="description" content="'+escapeMarkup(v.description)+'"><meta property="og:url" content="'+escapeMarkup(v.watch)+'"><meta property="og:description" content="'+escapeMarkup(v.description)+'"><script type="application/ld+json">'+json+'</script>';
}

export function videoSitemap(videos){
 const seen=new Set(),rows=[];
 for(const v of videos){if(!v||seen.has(v.watch))continue;seen.add(v.watch);rows.push("<url><loc>"+escapeMarkup(v.watch)+"</loc><video:video><video:thumbnail_loc>"+escapeMarkup(v.poster)+"</video:thumbnail_loc><video:title>"+escapeMarkup(v.title)+"</video:title><video:description>"+escapeMarkup(v.description)+"</video:description><video:content_loc>"+escapeMarkup(v.media)+"</video:content_loc><video:duration>"+v.duration+"</video:duration><video:publication_date>"+escapeMarkup(v.uploadDate)+"</video:publication_date></video:video></url>");}
 return '<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:video="http://www.google.com/schemas/sitemap-video/1.1">'+rows.join("")+"</urlset>";
}

export function selfTest(){
 const o="https://example.test",r={key:"Example painting.mp4",title:"A painting & its history",description:"A verified educational description for a historical painting.",uploadDate:"2026-12-01T10:00:00Z",durationSeconds:55,indexApproved:true,rightsApproved:true,releaseVerified:true,hidden:false,deleted:false,reviewOnly:false,posterVerified:true,mediaVerified:true};
 const v=eligibleVideo(r,o,true),h=videoHead(v),s=videoSitemap([v,v,null]);const c=[!!v,v.watch.endsWith("Example%20painting.mp4"),v.poster.endsWith("Example%20painting"),h.includes("VideoObject"),h.includes("PT55S"),h.includes('rel="canonical"'),s.includes("&amp;"),(s.match(/<url>/g)||[]).length===1,!videoSitemap([]).includes("<url>"),eligibleVideo(r,o,false)===null,eligibleVideo(r,o,undefined)===null,eligibleVideo({...r,indexApproved:false},o,true)===null,eligibleVideo({...r,rightsApproved:false},o,true)===null,eligibleVideo({...r,releaseVerified:false},o,true)===null,eligibleVideo({...r,hidden:true},o,true)===null,eligibleVideo({...r,deleted:true},o,true)===null,eligibleVideo({...r,reviewOnly:true},o,true)===null,eligibleVideo({...r,posterVerified:false},o,true)===null,eligibleVideo({...r,mediaVerified:false},o,true)===null,eligibleVideo({...r,key:"../private.mp4"},o,true)===null,eligibleVideo({...r,description:"Descrizione da completare"},o,true)===null,eligibleVideo({...r,durationSeconds:NaN},o,true)===null,eligibleVideo({...r,uploadDate:"1505"},o,true)===null,eligibleVideo(r,"https://example.test/other",true)===null,videoHead(null).includes("noindex"),!videoHead({...v,description:"</script><script>alert(1)</script>"}).includes("</script><script>")];return {passed:c.filter(Boolean).length,total:c.length};
}
