// Loopback-only browser/runner integration fixture. No outbound network calls.
import https from 'node:https';
import {readFileSync} from 'node:fs';
import {Readable} from 'node:stream';
import {resolve} from 'node:path';
import {handleStudio} from '../site/production-gateway.mjs';
import {environment,jwt,publicKey,PREFIX} from './studio_cloud_fixture.mjs';

const [seedDir,cert,keyfile,port='9443']=process.argv.slice(2);
if(!seedDir||!cert||!keyfile)throw Error('Provide prepared seed, local test certificate and key');
const origin='https://127.0.0.1:'+port,env=environment();env.STUDIO_PUBLIC_ORIGIN=origin;
const manifest=JSON.parse(readFileSync(resolve(seedDir,'objects.json'),'utf8'));
const seeded=new Map(manifest.objects.map(r=>[r.key,r]));
const originalGet=env.STUDIO_STORE.get.bind(env.STUDIO_STORE),originalHead=env.STUDIO_STORE.head.bind(env.STUDIO_STORE);
async function ensure(k){if(!env.STUDIO_STORE.map.has(k)&&seeded.has(k)){const row=seeded.get(k);await env.STUDIO_STORE.put(k,readFileSync(resolve(seedDir,row.file)),{httpMetadata:{contentType:row.content_type},customMetadata:{sha256:row.sha256}});}}
env.STUDIO_STORE.get=async(...args)=>{await ensure(args[0]);return originalGet(...args);};
env.STUDIO_STORE.head=async(...args)=>{await ensure(args[0]);return originalHead(...args);};
let dispatched=[];
globalThis.fetch=async(url,options={})=>{
  const path=String(url);
  if(path==='https://token.actions.githubusercontent.com/.well-known/jwks')return Response.json({keys:[publicKey]});
  if(path==='https://api.github.com/user')return Response.json({login:'GGIANLUCAA'});
  if(path.endsWith('/dispatches')){dispatched.push(JSON.parse(options.body).inputs.brief_path.replace(/^studio-job:/,''));return new Response(null,{status:204});}
  if(/\/actions\/runs\/\d+$/.test(path))return Response.json({id:12345,run_attempt:1,display_title:'Studio studio-job:'+dispatched.at(-1),head_sha:env.STUDIO_CODE_SHA,head_branch:'feature/artvision-curated-agent-skills-20261112',event:'workflow_dispatch',path:'.github/workflows/cinematic-director-v23.yml'});
  if(path.includes('/commits/'))return Response.json({sha:env.STUDIO_CODE_SHA});
  if(path.includes('/runs?'))return Response.json({workflow_runs:[]});
  if(path==='https://api.github.com/repos/GGIANLUCAA/Tra-le-pagine-')return Response.json({visibility:'public'});
  throw Error('Unexpected external network request');
};
const server=https.createServer({cert:readFileSync(cert),key:readFileSync(keyfile)},async(req,res)=>{
  try{
    if(req.url==='/__test/token'){res.setHeader('Content-Type','application/json');res.end(JSON.stringify({token:await jwt({},origin)}));return;}
    if(req.url==='/__test/dispatches'){res.setHeader('Content-Type','application/json');res.end(JSON.stringify({jobs:dispatched}));return;}
    const request=new Request(origin+req.url,{method:req.method,headers:req.headers,...(!['GET','HEAD'].includes(req.method)?{body:Readable.toWeb(req),duplex:'half'}:{})});
    const response=await handleStudio(request,env);res.writeHead(response.status,Object.fromEntries(response.headers));
    if(response.body)Readable.fromWeb(response.body).pipe(res);else res.end();
  }catch{res.writeHead(500);res.end('Local fixture failed');}
});
server.listen(Number(port),'127.0.0.1',()=>process.stdout.write('STUDIO_LOCAL_CLOUD_FIXTURE_READY\n'));
