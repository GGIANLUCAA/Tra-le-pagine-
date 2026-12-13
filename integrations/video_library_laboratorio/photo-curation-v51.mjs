// V5.1: only explicit, globally compared native editorial keeps enter the gallery.
export const aestheticGrades=['TOP ASSOLUTE','WOW','BELLISSIME','TOP','BELLE'];
export function verifiedCuration(raw){
 if(!raw||!['candidate','approved'].includes(raw.state)||!['visual-human','visual-model'].includes(raw.method)||!raw.evidence?.trim?.()||!raw.description?.trim?.()||raw.reviewResolution!=='native'||raw.globalComparisonComplete!==true||raw.curatedKeep!==true||!aestheticGrades.includes(raw.aesthetic)||typeof raw.duplicateGroup!=='string'||!raw.duplicateGroup.trim()||raw.duplicateGroup.length>200||typeof raw.reviewedAt!=='string'||!Number.isFinite(Date.parse(raw.reviewedAt)))return null;
 return {grade:raw.aesthetic,group:raw.duplicateGroup.trim(),reviewedAt:raw.reviewedAt,themes:[...new Set((Array.isArray(raw.themes)?raw.themes:[]).filter(x=>typeof x==='string'&&x.trim()&&x.length<=60))].slice(0,20)};
}
export function curatedRows(rows){
 const ids=new Map(),groups=new Map();
 for(const x of rows){if(!x?.curation||!x.id||!['candidate','approved'].includes(x.editorial?.state)||!aestheticGrades.includes(x.curation.grade)||!x.curation.group)continue;ids.set(x.id,x);}
 for(const x of ids.values()){const a=groups.get(x.curation.group)||[];a.push(x);groups.set(x.curation.group,a);}
 // Conflicting keeps in the same visual-equivalence group are never resolved by guess.
 return [...groups.values()].filter(a=>a.length===1).map(a=>a[0]);
}
