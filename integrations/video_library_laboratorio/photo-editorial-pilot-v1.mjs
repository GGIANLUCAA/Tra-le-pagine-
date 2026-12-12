// Documented direct visual observations; categories inferred only from documented observations.
// No synthetic scores, title guesses, rights approval, or publication authorization.
export const EDITORIAL_VERSION='photo-editorial-pilot-20261203-v2';
export const CATEGORY_LABELS=Object.freeze({
  "volti_espressioni": "Volti ed espressioni",
  "paesaggi_natura": "Paesaggi e natura",
  "emozioni_romanticismo": "Emozioni e romanticismo",
  "dettagli_nascosti": "Dettagli nascosti",
  "wow": "WOW",
  "composizione_artistica": "Composizione artistica",
  "scene_narrative": "Scene narrative"
});
const pilot=[
  {
    "sha256": "5969b3789b83725bbab52340371e5d5d0440d9e287496f722db1287e470b96f1",
    "group": "Heade",
    "status": "candidate",
    "categories": [
      "paesaggi_natura",
      "composizione_artistica"
    ],
    "reason": "Colibrì leggibile, fiori rossi, diagonale e profondità, immagine autonoma.",
    "evidence": "docs/ARTVISION_PHOTO_EDITORIAL_PILOT_20261202.md"
  },
  {
    "sha256": "0752ed06dd044a2b344cba0994f4566bbd20c7aa9966b659104f06db5d7781dc",
    "group": "Church",
    "status": "candidate",
    "categories": [
      "paesaggi_natura",
      "composizione_artistica"
    ],
    "reason": "Paesaggio atmosferico e cascata luminosa; confrontare ritaglio alternativo senza perdere profondità.",
    "evidence": "docs/ARTVISION_PHOTO_EDITORIAL_PILOT_20261202.md"
  },
  {
    "sha256": "95c7f54364adafa4b07dfd4352a1c49799cb8e41621b40cdd48d05302502e47b",
    "group": "Spilliaert",
    "status": "review",
    "categories": [
      "composizione_artistica"
    ],
    "reason": "Curve grafiche e mistero, ma figura tagliata in alto; confrontare campo più ampio.",
    "evidence": "docs/ARTVISION_PHOTO_EDITORIAL_PILOT_20261202.md"
  },
  {
    "sha256": "618d8c0b616657b067bd473bcf6d9bf6ee4825f44473028ee5f3da516036c899",
    "group": "Breton",
    "status": "review",
    "categories": [
      "scene_narrative",
      "volti_espressioni"
    ],
    "reason": "Tramonto e gesto promettenti, volto troppo a bordo, composizione sbilanciata.",
    "evidence": "docs/ARTVISION_PHOTO_EDITORIAL_PILOT_20261202.md"
  },
  {
    "sha256": "ca933f9ad985089a57e2ac74b944ed794fb6e28be07cb9aaece9c255d7eb6dba",
    "group": "Ahinora",
    "status": "review",
    "categories": [
      "volti_espressioni"
    ],
    "reason": "Sguardo e palette forti, riflessi del vetro e rumore evidente: cercare sorgente pulita.",
    "evidence": "docs/ARTVISION_PHOTO_EDITORIAL_PILOT_20261202.md"
  },
  {
    "sha256": "513fbfdabe0910253d9c242d8d2af84426ebf9be34d62488f4106caf9f41c2b9",
    "group": "Daumier",
    "status": "excluded_provisional",
    "categories": [],
    "reason": "Dettaglio frammentario, soggetto e punto focale poco leggibili.",
    "evidence": "docs/ARTVISION_PHOTO_EDITORIAL_PILOT_20261202.md"
  },
  {
    "sha256": "7d381fe818d9a5ba9882288848232ef01f106e2dfd32242ed19843f69714e560",
    "group": "Refugees",
    "status": "excluded_provisional",
    "categories": [
      "scene_narrative"
    ],
    "reason": "Ampia zona vuota e soggetti tagliati in basso; cercare variante migliore.",
    "evidence": "docs/ARTVISION_PHOTO_EDITORIAL_PILOT_20261202.md"
  },
  {
    "sha256": "0cb28ec9e47028a522f3e59f508c5fc290f95bac7d19c5dbcfc5fbf828dd244c",
    "group": "bocklin",
    "status": "review",
    "categories": [
      "paesaggi_natura"
    ],
    "reason": "Paesaggio con cielo predominante, soggetti piccoli, banda nera in alto e linea verticale della riproduzione. Non candidato Hero.",
    "evidence": "research/artvision-photo-social-calibration-20261202.json"
  },
  {
    "sha256": "1d7ddb6a000991d6114773e77f80346b6fb8a8f693d0d32956ae05dfa70f2999",
    "group": "burnejones",
    "status": "candidate",
    "categories": [
      "volti_espressioni",
      "composizione_artistica"
    ],
    "reason": "Tre volti, sguardo frontale e decorazione finissima; composizione autonoma forte. Verificare ritaglio 4:5 e titolo dell'opera.",
    "evidence": "research/artvision-photo-social-calibration-20261202.json"
  },
  {
    "sha256": "1adbe69f901a73dc026633eb3f4a2ab6c84b216fbbfd359f5494018d5400b264",
    "group": "khnopff",
    "status": "review",
    "categories": [
      "volti_espressioni"
    ],
    "reason": "Profilo delicato ma ampio margine di carta e segni deboli a dimensione mobile; cercare un taglio più significativo.",
    "evidence": "research/artvision-photo-social-calibration-20261202.json"
  },
  {
    "sha256": "425884ac8a469ab6feb57964b2fe6cd0cbb67a5a78dc21c18fa2b35f21387ca3",
    "group": "lafarge",
    "status": "candidate",
    "categories": [
      "composizione_artistica",
      "scene_narrative"
    ],
    "reason": "Figura intera incorniciata dalla vetrata, gesto leggibile e contrasti cromatici ricchi; mantenere struttura originale.",
    "evidence": "research/artvision-photo-social-calibration-20261202.json"
  },
  {
    "sha256": "1459e544677dd8b8628b57d1e9ccedd83e5c5388f7846c36a97b97657484448d",
    "group": "vedder",
    "status": "review",
    "categories": [
      "scene_narrative"
    ],
    "reason": "Gesto interessante ma bande nere sopra e sotto e margine di supporto; ritaglio da rivedere, non eliminare annotazione originale senza motivazione.",
    "evidence": "research/artvision-photo-social-calibration-20261202.json"
  },
  {
    "sha256": "3c61c22897802fe2767194c1e4c6d867da6df95faa01eb06f28524ea3f36568e",
    "group": "Hiroshige",
    "status": "candidate",
    "categories": [
      "scene_narrative",
      "composizione_artistica"
    ],
    "reason": "Acqua blu ritmata, figure in attraversamento e cielo arancione. Composizione vivace e leggibile; bordo chiaro superiore e piega verticale da confrontare con l'originale. Titolo specifico e diritti da verificare.",
    "evidence": "research/artvision-photo-visual-audit-20261203.json"
  },
  {
    "sha256": "78b619999f8522c74dd47f0f403f25e526fc131ce867e2286a06f1e583bcda33",
    "group": "Cole",
    "status": "candidate",
    "categories": [
      "composizione_artistica",
      "scene_narrative",
      "wow"
    ],
    "reason": "Architettura monumentale, corteo, riflessi sull'acqua e drappi dorati creano profondità e ricchezza narrativa. Confrontare un campo più largo per il tempio tagliato in alto; titolo e diritti da verificare.",
    "evidence": "research/artvision-photo-visual-audit-20261203.json"
  },
  {
    "sha256": "e92848cf2c4eb2679bb224afcc5a8a639fa6fcdff6aa44774b9be9650a06dbe5",
    "group": "Friedrich",
    "status": "candidate",
    "categories": [
      "paesaggi_natura",
      "composizione_artistica"
    ],
    "reason": "Albero spoglio, pietre innevate e cielo verde-azzurro; atmosfera invernale raccolta e tessitura fine. Adatto alla contemplazione più che a una proposta narrativa. Titolo e diritti da verificare.",
    "evidence": "research/artvision-photo-visual-audit-20261203.json"
  }
];
const bySha=new Map(pilot.map(x=>[x.sha256,x]));
export function editorialFor(sha){
  const x=bySha.get(sha);
  return {version:EDITORIAL_VERSION,status:x?.status||'unreviewed',categories:[...(x?.categories||[])],reason:x?.reason||'',evidence:x?.evidence||null,reviewMethod:x?'documented_direct_visual_observation':null,categoryMethod:x?'documented_observation_tags':null,scores:{beauty:null,emotion:null,socialPotential:null,photographicQuality:null,originality:null,fidelity:null},confidence:null,rightsStatus:'unverified',publicationApproved:false};
}
