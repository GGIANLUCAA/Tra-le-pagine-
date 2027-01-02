#!/usr/bin/env python3
"""Export a clearly labelled, read-only HTML design review with real local media.

No rendering, remote assets, account mutations or simulated production. Creates
an Android-reviewable file, not a deployed studio. Uses a loopback studio only.
"""
import argparse,base64,http.cookiejar,io,json,mimetypes,urllib.request
from pathlib import Path
from PIL import Image,ImageOps

ROOT=Path(__file__).resolve().parents[1]

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path);parser.add_argument('--proof',type=Path,required=True)
    args=parser.parse_args();base='http://127.0.0.1:8765'
    client=urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
    client.open(base+'/').close()
    def get(path):
        with client.open(base+path) as response:return response.read(),response.headers.get_content_type()
    def embedded(path):
        data,kind=get(path)
        if kind.startswith('image/'):
            with Image.open(io.BytesIO(data)) as image:
                image=ImageOps.exif_transpose(image).convert('RGB');image.thumbnail((1200,1280));buffer=io.BytesIO();image.save(buffer,format='JPEG',quality=82);data=buffer.getvalue();kind='image/jpeg'
        return 'data:'+kind+';base64,'+base64.b64encode(data).decode()
    def local(path):
        return 'data:'+(mimetypes.guess_type(path.name)[0] or 'application/octet-stream')+';base64,'+base64.b64encode(path.read_bytes()).decode()
    data=json.loads(get('/api/studio')[0]);data['engine_ready']=False;responses={'/api/session':{'authenticated':True,'password_required':False}}
    for t in data['templates']:
        t['cover']=embedded(t['cover']);t['hero']=embedded(t['hero'])
    for item in data['library']:item['cover']=embedded(item['cover'])
    for p in data['projects']:
        endpoint='/api/projects/'+p['id'];project=json.loads(get(endpoint)[0])
        for shot in project['shots']:shot['image']=embedded(shot['image'])
        responses[endpoint]=project
    responses['/api/studio']=data
    proof=dict(title='Collaudo reale del centro · 8,6 secondi',video=local(args.proof/'video.mp4'),cover=local(args.proof/'cover.jpg'),kit=local(args.proof/'kit.zip'))
    # The original application remains unchanged. The export cannot submit jobs.
    shim='window.fetch=async function(path,options={}){const data='+json.dumps(responses,ensure_ascii=False)+';return options.method&&options.method!=="GET"?Response.json({error:"Questa è l’anteprima del design. Per creare video serve collegare il servizio di montaggio."},{status:503}):Response.json(data[path]||{error:"Elemento non incluso nell’anteprima"},{status:data[path]?200:404});};'
    guard='document.addEventListener("click",event=>{const link=event.target.closest("a,button");if(!link)return;if(link.dataset.watch||link.id==="export-project"||link.getAttribute("href")?.startsWith("/api/")){event.preventDefault();event.stopImmediatePropagation();toast("Materiale disponibile nel servizio collegato. Puoi guardare il collaudo reale dal pulsante in alto.");}},true);'
    sample='document.querySelector("#preview-proof").onclick=()=>watch('+json.dumps(proof,ensure_ascii=False)+');'
    css=(ROOT/'site/production-studio.css').read_text()+'\n.design-preview-note{padding:14px 20px;background:#ddbd87;color:#29261f;font:13px/1.5 Arial,sans-serif;position:relative;z-index:50}.design-preview-note button{margin-left:12px;border:1px solid #59492d;padding:8px 12px;background:transparent;color:inherit;border-radius:6px;min-height:40px}@media(min-width:801px){.design-preview-note{margin-left:228px}}'
    html=(ROOT/'site/production-studio.html').read_text().replace('<link rel="stylesheet" href="/studio.css"><script src="/studio.js" defer></script>','<style>'+css+'</style>')
    html=html.replace('href="/control-center"','href="https://artvision-control-preview.600led.workers.dev/"')
    html=html.replace('<body>','<body><div class="design-preview-note"><strong>Anteprima navigabile del design.</strong> Questo file non avvia montaggi. Il servizio online deve ancora essere collegato.<button id="preview-proof">Guarda il collaudo reale</button></div>')
    js=shim+(ROOT/'site/production-studio.js').read_text().replace('setInterval(poll,2500);','/* Read-only snapshot: no polling. */')+guard+sample
    html=html.replace('</body>','<script>'+js.replace('</script','<\\/script')+'</script></body>')
    args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(html)
    print(json.dumps(dict(output=str(args.output),bytes=args.output.stat().st_size,read_only=True,embedded_real_proof=True)))

if __name__=='__main__':main()
