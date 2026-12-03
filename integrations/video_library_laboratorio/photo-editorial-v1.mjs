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
function normalizeReview(raw){
 if(!raw||typeof raw!=="object"||!["candidate","review","exclude","approved"].includes(raw.state)||!["visual-human","visual-model"].includes(raw.method)||typeof raw.evidence!=="string"||!raw.evidence.trim()||typeof raw.description!=="string"||!raw.description.trim())return null;
 const scores=Object.fromEntries(dimensions.map(k=>[k,typeof raw.scores?.[k]==="number"&&Number.isFinite(raw.scores[k])&&raw.scores[k]>=0&&raw.scores[k]<=100?raw.scores[k]:null]));
 return {state:raw.state,method:raw.method,evidence:raw.evidence.slice(0,500),description:raw.description.slice(0,1000),categories:[...new Set((Array.isArray(raw.categories)?raw.categories:[]).filter(x=>categories.includes(x)))],scores,rightsVerified:raw.rightsVerified===true,confidence:typeof raw.confidence==="number"&&Number.isFinite(raw.confidence)&&raw.confidence>=0&&raw.confidence<=1?raw.confidence:null};
}
function enrichPhoto(item,sidecar){
 const id=item.sha256;const p=Object.hasOwn(pilot,id)?pilot[id]:null;
 const source=sidecar?.schema==="artvision-photo-editorial-v1"&&sidecar.reviews&&Object.hasOwn(sidecar.reviews,id)?sidecar.reviews[id]:null;
 const review=normalizeReview(source)||normalizeReview(p?{...p,method:"visual-human",evidence:"docs/ARTVISION_PHOTO_EDITORIAL_PILOT_20261202.md"}:null);
 const socialIdeas=review&&["candidate","approved"].includes(review.state)?[...new Set(review.categories.map(c=>({volti:"L'emozione di un dipinto",paesaggi:"Arte da contemplare",emozioni:"Che cosa ti trasmette?",dettagli:"Il dettaglio che nessuno nota",wow:"Arte da contemplare",composizione:"Arte da contemplare",narrazione:"Dentro il dipinto"})[c]))]:[];
 const rank=review&&["candidate","approved"].includes(review.state)&&dimensions.every(k=>review.scores[k]!==null)?Math.round(dimensions.reduce((a,k)=>a+review.scores[k],0)/dimensions.length):null;
 return {...item,editorial:review,editorial_rank:rank,social_ideas:socialIdeas,publish_enabled:false,publication_status:"HOLD"};
}
function rankPhotos(items,category){
 return items.filter(x=>x.editorial_rank!==null&&Number.isFinite(x.editorial_rank)&&(!category||x.editorial?.categories.includes(category))).sort((a,b)=>b.editorial_rank-a.editorial_rank||a.id.localeCompare(b.id));
}
export { categories, dimensions, normalizeReview, enrichPhoto, rankPhotos };
