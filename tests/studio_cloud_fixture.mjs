// Local fixtures only. These keys/tokens are NOT production credentials.
import {webcrypto} from 'node:crypto';
globalThis.crypto??=webcrypto;
export class Bucket {
  constructor(){this.map=new Map();this.version=0;}
  async put(key,value,options={}){
    const bytes=new Uint8Array(await new Response(value).arrayBuffer());
    if(options.sha256){const actual=Buffer.from(await crypto.subtle.digest('SHA-256',bytes)).toString('hex');if(actual!==options.sha256)throw Error('checksum mismatch');}
    const old=this.map.get(key);
    if(options.onlyIf?.etagMatches&&old?.etag!==options.onlyIf.etagMatches)return null;
    if(options.onlyIf?.etagDoesNotMatch==='*'&&old)return null;
    const row={bytes,size:bytes.length,etag:'v'+(++this.version),httpMetadata:options.httpMetadata||{},customMetadata:options.customMetadata||{}};this.map.set(key,row);return {etag:row.etag};
  }
  async head(key){const r=this.map.get(key);return r?{...r,bytes:undefined}:null;}
  async get(key,options={}){
    const r=this.map.get(key);if(!r)return null;let bytes=r.bytes,range;
    const header=options.range?.get?.('Range');
    if(header){const m=header.match(/^bytes=(\d+)-(\d*)$/),start=Number(m[1]),end=m[2]?Math.min(Number(m[2]),r.size-1):r.size-1;bytes=bytes.slice(start,end+1);range={offset:start,length:bytes.length};}
    return {...r,range,body:new Blob([bytes]).stream(),json:async()=>JSON.parse(new TextDecoder().decode(r.bytes)),text:async()=>new TextDecoder().decode(r.bytes)};
  }
}
export const PREFIX='private-studio/v2/';
export const base='https://studio.example',codeSHA='a'.repeat(40);
export const pair=await crypto.subtle.generateKey({name:'RSASSA-PKCS1-v1_5',modulusLength:2048,publicExponent:new Uint8Array([1,0,1]),hash:'SHA-256'},true,['sign','verify']);
export const publicKey={...await crypto.subtle.exportKey('jwk',pair.publicKey),kid:'local-fixture-key',alg:'RS256',use:'sig'};
export function claims(origin=base){return {iss:'https://token.actions.githubusercontent.com',aud:origin+'/studio-production',exp:Date.now()/1000+600,nbf:Date.now()/1000-1,iat:Date.now()/1000,repository:'GGIANLUCAA/Tra-le-pagine-',repository_visibility:'public',ref:'refs/heads/feature/artvision-curated-agent-skills-20261112',event_name:'workflow_dispatch',actor:'GGIANLUCAA',workflow_ref:'GGIANLUCAA/Tra-le-pagine-/.github/workflows/cinematic-director-v23.yml@refs/heads/feature/artvision-curated-agent-skills-20261112',sha:codeSHA,workflow_sha:codeSHA,run_id:'12345',run_attempt:'1'};}
export async function jwt(overrides={},origin=base){const c={...claims(origin),...overrides},a=Buffer.from(JSON.stringify({alg:'RS256',kid:publicKey.kid})).toString('base64url'),b=Buffer.from(JSON.stringify(c)).toString('base64url'),s=await crypto.subtle.sign('RSASSA-PKCS1-v1_5',pair.privateKey,new TextEncoder().encode(a+'.'+b));return a+'.'+b+'.'+Buffer.from(s).toString('base64url');}
export async function seed(env){
  const sha=Buffer.from(await crypto.subtle.digest('SHA-256',new Uint8Array([1,2,3]))).toString('hex');
  await env.STUDIO_STORE.put(PREFIX+'blobs/'+sha+'.bin',new Uint8Array([1,2,3]));
  const asset={id:'a',file:'art.jpg',sha256:sha,creator:'Fixture Artist',role:'artwork',title:'Fixture Work',source_url:'https://museum.example/work',license:'CC0'};
  const music={...asset,file:'music.mp3',creator:'Fixture Music'};
  const recipe={schema:'artist-portrait-v1',id:'fixture_art',artist:'Fixture Artist',narrated:false,assets:[asset],music,shots:[{asset_id:'a',frames:258,crop:[0,0,1,1],purpose:'Inspect this work',layout:'whole_artwork',text_style:'none',caption:''}]};
  await env.STUDIO_STORE.put(PREFIX+'catalog.json',JSON.stringify({templates:[{id:'monet',name:'Fixture Artist',subtitle:'Fixture Works',hero_title:'Fixture Work',recipe,files:[{file:'art.jpg',sha256:sha},{file:'music.mp3',sha256:sha}]}]}));
}
export function environment(){return {STUDIO_STORE:new Bucket(),STUDIO_SESSION_SECRET:'local-test-only-not-a-production-secret-value',STUDIO_PUBLIC_ORIGIN:base,STUDIO_CODE_SHA:codeSHA,STUDIO_EXECUTION_ENABLED:'true'};}
