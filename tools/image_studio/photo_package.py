"""Package public CC0 originals only, never private video frames or social posts."""
import argparse, hashlib, html, io, json
from pathlib import Path
from PIL import Image, ImageCms, ImageOps

def sha(path):
    with open(path,'rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()

def build(source, checkpoint, out):
    items=json.loads(Path(checkpoint).read_text(encoding='utf-8'))['items']
    if not 1<=len(items)<=7 or len({i['accession'] for i in items})!=len(items): raise ValueError('UNEXPECTED_SOURCE_SET')
    out=Path(out);out.mkdir(parents=True,exist_ok=False)
    cards=[]; records=[]
    profile=ImageCms.ImageCmsProfile(ImageCms.createProfile('sRGB'))
    for i in items:
        a=i['accession']
        if a not in {'1958.39','1915.721','1945.350','1980.250','1927.1984','1925.802','1929.874'} or i['license']!='CC0':raise ValueError('SOURCE_NOT_ALLOWLISTED')
        p=Path(source)/a/'original.jpg'
        source_manifest=json.loads((p.parent/'manifest.json').read_text(encoding='utf-8'))
        if source_manifest['accession']!=a or source_manifest['license']!='CC0' or sha(p)!=i['sha256'] or source_manifest['sha256']!=i['sha256']:raise ValueError('SOURCE_IDENTITY_OR_RIGHTS')
        with Image.open(p) as raw:
            if raw.format!='JPEG' or raw.size!=(i['width'],i['height']):raise ValueError('SOURCE_DIMENSIONS')
            im=ImageOps.exif_transpose(raw)
            icc=raw.info.get('icc_profile')
            if icc:
                im=ImageCms.profileToProfile(im,ImageCms.ImageCmsProfile(io.BytesIO(icc)),profile,outputMode='RGB')
                color='ICC converted to sRGB'
            else:
                im=im.convert('RGB');color='untagged source assumed sRGB; visual verification pending'
            im.thumbnail((2048,2048),Image.Resampling.LANCZOS)
            file=out/(a+'.jpg')
            im.save(file,'JPEG',quality=95,subsampling=0,icc_profile=profile.tobytes(),optimize=True)
            size=im.size
        with Image.open(file) as check: check.load();assert check.size==size
        cap=i['caption']+'\n'+i['source']
        (out/(a+'.txt')).write_text(cap,encoding='utf-8')
        records.append({'accession':a,'title':i['title'],'artist':i['artist'],'source':i['source'],'license':'CC0','source_sha256':i['sha256'],'image':file.name,'sha256':sha(file),'width':size[0],'height':size[1],'bytes':file.stat().st_size,'transform':'whole image, no crop, no upscale, no title overlays','color':color,'status':'HOLD_VISUAL_EDITORIAL_QA','caption_state':'DRAFT','publish_enabled':False})
        esc=html.escape
        cards.append(f'<article><img src="{file.name}" alt="{esc(i["title"],quote=True)}" loading="lazy"><h2>{esc(i["title"])} — {esc(i["artist"])}</h2><p>{size[0]} × {size[1]} · CC0 · Da revisionare</p><p><a href="{file.name}" download>Scarica JPEG</a> · <a href="{a}.txt" download>Scarica descrizione</a> · <a href="{esc(i["source"],quote=True)}">Fonte museo</a></p><pre>{esc(cap)}</pre></article>')
    (out/'manifest.json').write_text(json.dumps({'schema':'image-studio-photo-package-v1','publish_enabled':False,'approved':0,'items':records},indent=2,ensure_ascii=False),encoding='utf-8')
    (out/'index.html').write_text('<!doctype html><html lang="it"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>VisioneVideo — Image Studio</title><style>body{font:16px system-ui;background:#f6f5f2;color:#292724;margin:0;padding:16px}main{max-width:920px;margin:auto}article{background:white;border:1px solid #ddd7cc;border-radius:12px;padding:14px;margin:18px 0}img{display:block;width:100%;max-height:680px;object-fit:contain;background:#f5f3ee}h2{font-size:19px}pre{white-space:pre-wrap;overflow-wrap:anywhere;font:inherit;line-height:1.55}a{color:#295c78}</style><main><h1>Image Studio — Raccolta fotografica</h1><p>Riproduzioni museali CC0, senza tagli o scritte. Candidati privi di approvazione editoriale; nessuna pubblicazione Facebook.</p>'+''.join(cards)+'</main></html>',encoding='utf-8')
    print('PHOTO_PACKAGE',json.dumps(records,ensure_ascii=False))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source');p.add_argument('checkpoint');p.add_argument('out');a=p.parse_args();build(a.source,a.checkpoint,a.out)
