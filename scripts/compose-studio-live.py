#!/usr/bin/env python3
"""Compose the studio into a saved live Worker without downgrading its dashboard.

Input is the existing single-module Worker after multipart extraction. No API
calls or deployment. Preserve the live PAGE/backend, add the studio entrance,
same-origin routes and the reviewed production gateway from this repository.
"""
import argparse,hashlib,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def compose(snapshot):
    source=Path(snapshot).read_text();start=source.index('const PAGE = ')+len('const PAGE = ')
    html,end=json.JSONDecoder().raw_decode(source[start:])
    if 'href="/studio"' not in html:
        marker='<a class="site-switch" href="https://video-library-studio.600led.workers.dev/"'
        if marker not in html:raise ValueError('Review the current dashboard header before composition')
        html=html.replace(marker,'<a class="site-switch" href="/studio" aria-label="Apri lo studio e crea un video">＋ <span>Crea video</span></a>'+marker,1)
        html=html.replace('</head>','<style>header .buttons{flex-wrap:wrap}@media(max-width:790px){header .buttons .readonly{flex-basis:100%}header .buttons .site-switch{flex:1;min-width:0}}</style></head>',1)
    source=source[:start]+json.dumps(html,ensure_ascii=False)+source[start+end:]
    routes=(ROOT/'site/control-center-preview.worker.js').read_text()
    routes=routes[routes.index('  const productionPath='):routes.index('\n  if(request.method!=="GET")')].replace("await import('./production-gateway.mjs')",'{handleStudio:CLOUD_STUDIO_DEPLOYED}')
    marker='  const path=new URL(request.url).pathname;';pos=source.rfind(marker)
    if pos<0 or 'CLOUD_STUDIO_DEPLOYED' in source:raise ValueError('Expected the original live dashboard snapshot')
    redirect='\n  if(path==="/control-center")return Response.redirect(new URL("/",request.url),302);'
    source=source[:pos+len(marker)]+redirect+'\n'+routes+source[pos+len(marker):]
    gateway='\n'.join(line.removeprefix('export ') for line in (ROOT/'site/production-gateway.mjs').read_text().splitlines())
    return 'const CLOUD_STUDIO_DEPLOYED=(()=>{\n'+gateway+'\nreturn handleStudio;\n})();\n'+source
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--snapshot',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();data=compose(a.snapshot);a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(data);print(json.dumps({'bytes':len(data.encode()),'sha256':hashlib.sha256(data.encode()).hexdigest(),'deployed':False}))
