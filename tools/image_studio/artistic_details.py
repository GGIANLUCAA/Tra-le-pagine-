"""Produce intentionally selected details from exact archived originals; no publication."""
import io, json, os, hashlib, html, base64
from pathlib import Path
from urllib.parse import quote
import requests
from PIL import Image, ImageCms, ImageOps, ImageDraw
from private_archive import BASE, store, check_domains, sha

PLAN=Path('research/image-studio-artistic-crop-plan-20261202.json')
INDEX='8d31ff8a76543be47453bf408c7db4349bbe89ea9655cc0648d2f554adaa21a8'
def main():
    s=requests.Session();s.headers['Authorization']='Bearer '+os.environ['IMAGE_R2_TOKEN']
    check_domains(s)
    def get(key,expected):
        r=s.get(BASE+'/objects/'+quote(key,safe=''),timeout=(15,90),allow_redirects=False)
        if r.status_code!=200 or sha(r.content)!=expected: raise ValueError('EXACT_SOURCE_READ_FAILED')
        return r.content
    catalog=json.loads(get('image-studio/v1/index/'+INDEX+'.json',INDEX))
    src={x['accession']:x for x in catalog['items']}
    plan=json.loads(PLAN.read_text())
    out=Path(os.environ['RUNNER_TEMP'])/'artistic-details';out.mkdir(exist_ok=False)
    rows=[];cards=[]; proofs=[]
    profile=ImageCms.ImageCmsProfile(ImageCms.createProfile('sRGB'))
    for entry in plan['items']:
        a=entry['a'];item=src[a]
        assert item['license']=='CC0' and item['publish_enabled'] is False
        ref=item['objects']['original']
        raw=Image.open(io.BytesIO(get(ref['key'],ref['sha256'])))
        icc=raw.info.get('icc_profile')
        im=ImageOps.exif_transpose(raw)
        if icc: im=ImageCms.profileToProfile(im,ImageCms.ImageCmsProfile(io.BytesIO(icc)),profile,outputMode='RGB')
        else: im=im.convert('RGB')
        w,h=im.size;pw,ph=entry['size']
        assert abs(w/h-pw/ph)<.012,'PROOF_ASPECT_MISMATCH'
        for slug,title,box,reason,role in entry['crops']:
            assert 0<=box[0]<box[2]<=pw and 0<=box[1]<box[3]<=ph
            coords=[round(box[0]*w/pw),round(box[1]*h/ph),round(box[2]*w/pw),round(box[3]*h/ph)]
            crop=im.crop(coords)
            assert min(crop.size)>=640,'INSUFFICIENT_NATIVE_RESOLUTION'
            native=crop.size;crop.thumbnail((2048,2048),Image.Resampling.LANCZOS)
            file=out/(slug+'.jpg');crop.save(file,'JPEG',quality=95,subsampling=0,icc_profile=profile.tobytes(),optimize=True)
            data=file.read_bytes();hash_=sha(data)
            key=f'image-studio/v1/details/{a}/{slug}-{hash_}.jpg'
            readback=store(s,data,key,'image/jpeg')
            rec={'id':slug,'accession':a,'title':title,'work':item['title'],'artist':item['artist'],'source':item['source'],'license':'CC0','role':role,'reason':reason,'crop_box_source_px':coords,'native_crop_dimensions':native,'output_dimensions':crop.size,'source_sha256':ref['sha256'],'sha256':hash_,'key':key,'bytes':len(data),'readback':readback,'label':'Dettaglio dell’opera','state':'HOLD_FINAL_VISUAL_AND_PUBLICATION_QA','publish_enabled':False}
            rows.append(rec)
            e=html.escape
            cards.append(f'<article><img src="{slug}.jpg" alt="{e(title,quote=True)}"><h2>{e(title)}</h2><p>{e(item["artist"])} — {e(item["title"])} · dettaglio · {role}</p><p>{e(reason)}</p><a download href="{slug}.jpg">Scarica JPEG</a> · <a href="{e(item["source"],quote=True)}">Fonte museo</a></article>')
            thumb=crop.copy();thumb.thumbnail((240,240));proofs.append((slug,thumb))
            print('DETAIL_SAVED',slug,crop.size,readback,flush=True)
    manifest={'schema':'image-studio-artistic-details-v1','publish_enabled':False,'approved_for_publication':0,'items':rows}
    stable=json.loads(json.dumps(manifest))
    for row in stable['items']: row.pop('readback')
    payload=json.dumps(stable,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()
    mh=sha(payload);key=f'image-studio/v1/details-index/{mh}.json';store(s,payload,key,'application/json')
    (out/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
    (out/'index.html').write_text('<!doctype html><html lang="it"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>VisioneVideo — Dettagli artistici</title><style>body{font:16px system-ui;background:#f4f2ee;color:#292724;margin:0;padding:16px}main{max-width:980px;margin:auto}article{background:white;border:1px solid #ddd7cc;border-radius:12px;padding:14px;margin:18px 0}img{display:block;width:100%;max-height:680px;object-fit:contain;background:#f5f3ee}h2{font-size:20px}a{color:#295c78}</style><main><h1>VisioneVideo — Dettagli artistici</h1><p>Selezione di ritagli dalle opere museali; da revisionare prima della pubblicazione.</p>'+''.join(cards)+'</main></html>',encoding='utf-8')
    for start in range(0,len(proofs),6):
        group=proofs[start:start+6]
        sheet=Image.new('RGB',(780,540),'#f4f2ee');draw=ImageDraw.Draw(sheet)
        for i,(slug,thumb) in enumerate(group):
            x=(i%3)*260;y=(i//3)*270
            sheet.paste(thumb,(x+(260-thumb.width)//2,y+(240-thumb.height)//2));draw.text((x+7,y+244),slug,fill='black')
        sheet.save(out/f'proof-{start//6+1}.jpg',quality=85)
        b=io.BytesIO();sheet.save(b,'JPEG',quality=72)
        print('CROP_PROOF '+str(start//6+1)+' '+base64.b64encode(b.getvalue()).decode(),flush=True)
    print('DETAIL_ARCHIVE_VERIFIED',len(rows),'INDEX_SHA256',mh,flush=True)
if __name__=='__main__':main()
