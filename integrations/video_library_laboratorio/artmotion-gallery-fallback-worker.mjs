// Separate, read-only fallback for the Studio owner. Reuses existing Studio auth
// through an internal Cloudflare Service Binding; never stores or logs the token.
import {handleArtMotion} from './artmotion-gallery-v1.mjs';
export async function owner(req,env){
 const auth=req.headers.get('authorization')||'';
 if(!/^Bearer [^\s]{32,180}$/.test(auth)||!env.STUDIO)return false;
 try{
  const res=await env.STUDIO.fetch(new Request('https://video-library-studio.600led.workers.dev/api/catalog',{headers:{authorization:auth,'cache-control':'no-store'}}));
  if(!res.ok)return false;
  const data=await res.json();
  return data?.admin===true&&Array.isArray(data.items);
 }catch{return false}
}
export default {async fetch(req,env){
 const u=new URL(req.url);
 if(req.method!=='GET')return new Response('Method not allowed',{status:405,headers:{'cache-control':'no-store'}});
 if(u.pathname==='/')return Response.redirect(new URL('/artmotion',u),302);
 const paths=['/artmotion','/assets/artmotion-gallery-v1.js','/api/artmotion','/api/artmotion/media'];
 if(!paths.includes(u.pathname))return new Response('Not found',{status:404,headers:{'cache-control':'no-store'}});
 const authorized=u.pathname.startsWith('/api/')&&await owner(req,env);
 return handleArtMotion(req,env,authorized);
}};
