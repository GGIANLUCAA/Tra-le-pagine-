// ArtVision Photo Studio: read-only editorial metadata; no automatic publication.
const categories=["volti","paesaggi","emozioni","dettagli","wow","composizione","narrazione"];
const dimensions=["beauty","emotion","social","quality","originality","fidelity"];
// Historical visual pilot; labels are preliminary, no numeric ratings were measured.
const pilot={
  "5969b3789b83725bbab52340371e5d5d0440d9e287496f722db1287e470b96f1": {
    "state": "candidate",
    "categories": [
      "paesaggi",
      "dettagli",
      "composizione"
    ],
    "description": "Colibrì leggibile, fiori rossi, diagonale e profondità; immagine autonoma."
  },
  "0752ed06dd044a2b344cba0994f4566bbd20c7aa9966b659104f06db5d7781dc": {
    "state": "candidate",
    "categories": [
      "paesaggi",
      "composizione"
    ],
    "description": "Paesaggio atmosferico e cascata luminosa; confrontare un ritaglio alternativo senza perdere profondità."
  },
  "95c7f54364adafa4b07dfd4352a1c49799cb8e41621b40cdd48d05302502e47b": {
    "state": "review",
    "categories": [
      "composizione",
      "emozioni"
    ],
    "description": "Curve grafiche e mistero; figura tagliata in alto, da confrontare con campo più ampio."
  },
  "618d8c0b616657b067bd473bcf6d9bf6ee4825f44473028ee5f3da516036c899": {
    "state": "review",
    "categories": [
      "emozioni",
      "narrazione"
    ],
    "description": "Tramonto e gesto promettenti; volto troppo a bordo e composizione sbilanciata."
  },
  "ca933f9ad985089a57e2ac74b944ed794fb6e28be07cb9aaece9c255d7eb6dba": {
    "state": "review",
    "categories": [
      "volti",
      "composizione"
    ],
    "description": "Sguardo e palette forti; riflessi del vetro e rumore evidente."
  },
  "513fbfdabe0910253d9c242d8d2af84426ebf9be34d62488f4106caf9f41c2b9": {
    "state": "exclude",
    "categories": [
      "dettagli"
    ],
    "description": "Dettaglio frammentario, soggetto e punto focale poco leggibili."
  },
  "7d381fe818d9a5ba9882288848232ef01f106e2dfd32242ed19843f69714e560": {
    "state": "exclude",
    "categories": [
      "narrazione"
    ],
    "description": "Ampia zona vuota e soggetti tagliati in basso; cercare variante migliore."
  }
};
const reviewedFrames={
  "5969b3789b83725bbab52340371e5d5d0440d9e287496f722db1287e470b96f1":{"state":"candidate","method":"visual-model","evidence":"Exact R2 JPEG visually inspected 2026-12-03; branch, bird, flowers, vine and background align with Met object 11052; editorial scores are subjective; source lineage of video still not audited.","description":"Il colibrì è il punto focale, circondato dai grandi fiori rossi e dalle curve del tralcio. La luce diffusa e il fondo velato rendono leggibile il dettaglio anche in verticale.","categories":["paesaggi","dettagli","composizione","wow"],"scores":{"beauty":91,"emotion":84,"social":86,"quality":88,"originality":86,"fidelity":92},"confidence":0.94,"visualMatch":{"status":"visual_match","work":"Hummingbird and Passionflowers","artist":"Martin Johnson Heade","year":"ca. 1875–85","source":"https://www.metmuseum.org/art/collection/search/11052"},"socialDraft":{"rubric":"Il dettaglio che nessuno nota","it":"Tra i petali rossi, un minuscolo colibrì si posa sul tralcio. Le curve della pianta conducono lo sguardo verso l'uccello, mentre il bosco si perde nella foschia.","en":"Among the scarlet petals, a tiny hummingbird rests on a vine. The curling stems lead the eye toward the bird as the forest fades into mist.","alt_it":"Colibrì posato su un tralcio tra grandi passiflore rosse e vegetazione immersa nella foschia.","alt_en":"A perched hummingbird among large red passionflowers and misty vegetation.","hashtags":["#MartinJohnsonHeade","#ArtDetails","#NatureInArt","#ArtVision"],"format":"Originale verticale; verificare il ritaglio 4:5 senza tagliare colibrì e fiori."},"rightsVerified":false},
  "0752ed06dd044a2b344cba0994f4566bbd20c7aa9966b659104f06db5d7781dc":{"state":"candidate","method":"visual-model","evidence":"Exact R2 JPEG visually inspected 2026-12-03; mountain folds, river, cliff and waterfall align with Met object 10481; editorial scores are subjective; source lineage of video still not audited.","description":"La valle si apre tra montagne velate e vegetazione dorata; la cascata luminosa in basso conduce lo sguardo verso il primo piano. Il ritaglio conserva la profondità, ma esclude parte del panorama originale.","categories":["paesaggi","composizione","emozioni"],"scores":{"beauty":89,"emotion":84,"social":79,"quality":88,"originality":81,"fidelity":90},"confidence":0.93,"visualMatch":{"status":"visual_match","work":"Heart of the Andes","artist":"Frederic Edwin Church","year":"1859","source":"https://www.metmuseum.org/art/collection/search/10481"},"socialDraft":{"rubric":"Arte da contemplare","it":"Le montagne svaniscono nella luce, mentre l'acqua scende tra le rocce. Church ha dipinto un paesaggio in cui ogni distanza invita a guardare più a lungo.","en":"The mountains dissolve into light while water cascades between the rocks. Church painted a landscape in which every layer invites the eye to linger.","alt_it":"Valle montuosa con vegetazione verde e dorata, fiume e cascata luminosa in primo piano.","alt_en":"Mountain valley with green and golden vegetation, a river and a bright foreground waterfall.","hashtags":["#FredericEdwinChurch","#LandscapePainting","#ArtDetails","#ArtVision"],"format":"Originale verticale; per il 4:5 preservare cascata e profondità, senza deformazioni."},"rightsVerified":false},

  "cac1429311af73d88daa8f36da7e164b2c74255366b9f8ad0e4e3e8aed58315b": {
    "state": "candidate",
    "method": "visual-model",
    "evidence": "Direct visual inspection of exact private R2 JPEG, 2026-12-03; attribution hypothesis: https://mnp.art.pl/rogalin-archiwum/wirtualne-muzeum/malarstwo/melancholia.html",
    "description": "Una folla di figure e gesti attraversa la scena; le diagonali e il contrasto tra rossi e blu creano tensione. Inquadratura ricca, ma affollata: confrontare anche un dettaglio più leggibile.",
    "categories": [
      "narrazione",
      "emozioni",
      "composizione"
    ],
    "scores": {
      "beauty": 86,
      "emotion": 90,
      "social": 77,
      "quality": 84,
      "originality": 78,
      "fidelity": null
    },
    "confidence": 0.75,
    "attributionCandidate": {
      "work": "Melancholia",
      "artist": "Jacek Malczewski",
      "year": "1890–1894",
      "source": "https://mnp.art.pl/rogalin-archiwum/wirtualne-muzeum/malarstwo/melancholia.html",
      "status": "candidate"
    },
    "rightsVerified": false
  },
  "141ac481132146ebf5f4563f09ff7adb32b24f15e7d6eae64a8f0a7ea6b7176e": {
    "state": "review",
    "method": "visual-model",
    "evidence": "Direct visual inspection of exact private R2 JPEG, 2026-12-03; title not established",
    "description": "Profilo femminile al margine sinistro, veste giallo-verde e sfondo quieto. Colore e intimità interessanti, ma il taglio molto stretto lascia incompleto il gesto; verificare una versione più ampia.",
    "categories": [
      "volti",
      "emozioni",
      "dettagli"
    ],
    "scores": {
      "beauty": 76,
      "emotion": 80,
      "social": 68,
      "quality": 77,
      "originality": 70,
      "fidelity": null
    },
    "confidence": 0.72,
    "rightsVerified": false
  }
};
function verifiedVisualMatch(raw){
 if(raw?.status!=='visual_match'||typeof raw.work!=='string'||!raw.work.trim()||typeof raw.artist!=='string'||!raw.artist.trim()||typeof raw.source!=='string')return null;
 let url;try{url=new URL(raw.source)}catch{return null}
 if(url.protocol!=='https:'||url.username||url.password||!url.hostname)return null;
 return {status:'visual_match',work:raw.work.slice(0,200),artist:raw.artist.slice(0,200),year:String(raw.year||'').slice(0,40),source:url.href};
}
function normalizeDraft(raw){
 if(!raw||typeof raw!=='object')return null;
 const fields=['rubric','it','en','alt_it','alt_en','format'];
 if(!fields.every(k=>typeof raw[k]==='string'&&raw[k].trim()))return null;
 return {...Object.fromEntries(fields.map(k=>[k,raw[k].slice(0,1500)])),hashtags:[...new Set((Array.isArray(raw.hashtags)?raw.hashtags:[]).filter(x=>typeof x==='string'&&/^#[a-zA-Z0-9_]{1,60}$/.test(x)))].slice(0,8)};
}
function socialSheet(item,review,match){
 if(!review?.socialDraft||!match||!['candidate','approved'].includes(review.state))return null;
 const draft=review.socialDraft,credit=match.artist+' — '+match.work+(match.year?' ('+match.year+')':'');
 return {...draft,credit,source:match.source,photo_sha256:item.sha256,publication_status:'HOLD',publish_enabled:false,rights_status:'Verificare provenienza e diritti del fotogramma, oltre alla fonte museale.'};
}
function normalizeReview(raw){
 if(!raw||typeof raw!=="object"||!["candidate","review","exclude","approved"].includes(raw.state)||!["visual-human","visual-model"].includes(raw.method)||typeof raw.evidence!=="string"||!raw.evidence.trim()||typeof raw.description!=="string"||!raw.description.trim())return null;
 const scores=Object.fromEntries(dimensions.map(k=>[k,typeof raw.scores?.[k]==="number"&&Number.isFinite(raw.scores[k])&&raw.scores[k]>=0&&raw.scores[k]<=100?raw.scores[k]:null]));
 return {state:raw.state,method:raw.method,evidence:raw.evidence.slice(0,500),description:raw.description.slice(0,1000),categories:[...new Set((Array.isArray(raw.categories)?raw.categories:[]).filter(x=>categories.includes(x)))],scores,attributionCandidate:raw.attributionCandidate?.status==='candidate'&&typeof raw.attributionCandidate.work==='string'&&typeof raw.attributionCandidate.source==='string'?{work:raw.attributionCandidate.work.slice(0,200),artist:String(raw.attributionCandidate.artist||'').slice(0,200),year:String(raw.attributionCandidate.year||'').slice(0,30),source:raw.attributionCandidate.source.slice(0,500),status:'candidate'}:null,visualMatch:verifiedVisualMatch(raw.visualMatch),socialDraft:normalizeDraft(raw.socialDraft),rightsVerified:raw.rightsVerified===true,confidence:typeof raw.confidence==="number"&&Number.isFinite(raw.confidence)&&raw.confidence>=0&&raw.confidence<=1?raw.confidence:null};
}
function enrichPhoto(item,sidecar){
 const id=item.sha256;const p=Object.hasOwn(pilot,id)?pilot[id]:null;
 const source=sidecar?.schema==="artvision-photo-editorial-v1"&&sidecar.reviews&&Object.hasOwn(sidecar.reviews,id)?sidecar.reviews[id]:null;
 const review=normalizeReview(source)||normalizeReview(Object.hasOwn(reviewedFrames,id)?reviewedFrames[id]:null)||normalizeReview(p?{...p,method:"visual-model",evidence:"docs/ARTVISION_PHOTO_EDITORIAL_PILOT_20261202.md (historical direct visual pilot; human review not documented)"}:null);
 const socialIdeas=review&&["candidate","approved"].includes(review.state)?[...new Set(review.categories.map(c=>({volti:"L'emozione di un dipinto",paesaggi:"Arte da contemplare",emozioni:"Che cosa ti trasmette?",dettagli:"Il dettaglio che nessuno nota",wow:"Arte da contemplare",composizione:"Arte da contemplare",narrazione:"Dentro il dipinto"})[c]))]:[];
 const rank=review&&["candidate","approved"].includes(review.state)&&dimensions.every(k=>review.scores[k]!==null)?Math.round(dimensions.reduce((a,k)=>a+review.scores[k],0)/dimensions.length):null;
 const match=review?.visualMatch||null;
 const attribution_pending=!match&&(!item.artist||!item.work||/da verificare|da identificare|sconosciut|unknown/i.test(item.work+' '+item.artist));
 return {...item, ...(match?{manifest_work:item.work,manifest_artist:item.artist,work:match.work,artist:match.artist,year:match.year,source:match.source}:{}),attribution_pending,attribution_status:match?'visual_match':attribution_pending?'pending':'manifest_only',editorial:review,editorial_rank:rank,social_ideas:socialIdeas,social_draft:socialSheet(item,review,match),publish_enabled:false,publication_status:"HOLD"};
}
function rankPhotos(items,category){
 return items.filter(x=>x.editorial_rank!==null&&Number.isFinite(x.editorial_rank)&&(!category||x.editorial?.categories.includes(category))).sort((a,b)=>b.editorial_rank-a.editorial_rank||a.id.localeCompare(b.id));
}
// Review queue is triage, never an aesthetic assessment. Round-robin across videos
// avoids spending the entire budget on similar frames from one source.
function buildReviewQueue(items,limit=24){
 const safeLimit=Math.max(0,Math.min(200,Number.isFinite(limit)?Math.floor(limit):24));
 const groups=new Map(),seen=new Set();
 const unique=[...items].filter(x=>x&&typeof x.id==='string'&&/^[a-f0-9]{64}$/.test(x.id)).sort((a,b)=>a.id.localeCompare(b.id));
 for(const x of unique){
  if(seen.has(x.id))continue;seen.add(x.id);
  if(x.editorial?.state==='exclude'||(x.attribution_status==='visual_match'&&x.editorial_rank!==null&&x.social_draft))continue;
  const group=x.source_video||x.accession||x.id;
  const stage=x.editorial?.state==='candidate'?'candidate_followup':x.editorial?'review_followup':'unreviewed';
  const rank=stage==='candidate_followup'?0:stage==='unreviewed'?1:2;
  const row={id:x.id,sha256:x.sha256||x.id,manifest_ref:x.manifest_ref||null,source_video:x.source_video||null,artist_hint:x.artist||null,work_hint:x.work||null,stage,attribution_status:x.attribution_status||'pending',technical_rank:Number.isFinite(x.technical_rank)?x.technical_rank:null,timestamp_seconds:Number.isFinite(x.timestamp_seconds)?x.timestamp_seconds:null,group,priority:rank,publication_status:'HOLD'};
  if(!groups.has(group))groups.set(group,[]);groups.get(group).push(row);
 }
 const cmp=(a,b)=>a.priority-b.priority||(b.technical_rank??-Infinity)-(a.technical_rank??-Infinity)||a.id.localeCompare(b.id);
 for(const rows of groups.values())rows.sort(cmp);
 const output=[];
 while(groups.size&&output.length<safeLimit){
  const round=[...groups.entries()].sort((a,b)=>cmp(a[1][0],b[1][0])||a[0].localeCompare(b[0]));
  for(const [group,rows] of round){if(output.length>=safeLimit)break;const {priority,...row}=rows.shift();output.push(row);if(!rows.length)groups.delete(group);}
 }
 return output;
}
export { categories, dimensions, normalizeReview, enrichPhoto, rankPhotos, buildReviewQueue };
