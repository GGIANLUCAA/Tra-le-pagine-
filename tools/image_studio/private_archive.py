"""Archive exact CC0 originals and derivatives in an isolated content-addressed R2 namespace."""
import argparse, hashlib, json, os, re
from pathlib import Path
from urllib.parse import quote
import requests

BUCKET='artvision-studio-private'
ACCOUNT='f2d42f60b79600cec7a84a2238ddc509'
ALLOWED={'1958.39','1915.721','1945.350','1980.250','1927.1984','1925.802','1929.874'}
BASE=f'https://api.cloudflare.com/client/v4/accounts/{ACCOUNT}/r2/buckets/{BUCKET}'
def sha(data): return hashlib.sha256(data).hexdigest()

def store(session,data,key,content_type):
    if not key.startswith('image-studio/v1/'): raise ValueError('NAMESPACE')
    if len(data)>30*1024*1024: raise ValueError('SIZE_LIMIT')
    url=BASE+'/objects/'+quote(key,safe='')
    r=session.get(url,timeout=(15,90),allow_redirects=False)
    if r.status_code==200:
        if sha(r.content)!=sha(data): raise ValueError('EXISTING_HASH_MISMATCH')
        return 'existing_verified'
    if r.status_code!=404: raise RuntimeError(f'READ_STATUS_{r.status_code}')
    r=session.put(url,data=data,headers={'Content-Type':content_type},timeout=(15,90),allow_redirects=False)
    if r.status_code not in (200,201,204): raise RuntimeError(f'WRITE_STATUS_{r.status_code}')
    r=session.get(url,timeout=(15,90),allow_redirects=False)
    if r.status_code!=200 or sha(r.content)!=sha(data): raise RuntimeError('READBACK_MISMATCH')
    return 'created_verified'

def check_domains(s):
    for suffix in ('managed','custom'):
        r=s.get(BASE+'/domains/'+suffix,timeout=30,allow_redirects=False)
        if r.status_code!=200: raise RuntimeError('DOMAIN_CHECK_FAILED')
        obj=r.json()['result']
        if suffix=='managed' and obj.get('enabled') is not False: raise RuntimeError('PUBLIC_DOMAIN')
        if suffix=='custom' and obj.get('domains')!=[]: raise RuntimeError('CUSTOM_DOMAIN')

def collect(sources,packages):
    src={}
    for root in sources:
        for p in Path(root).glob('*/manifest.json'):
            m=json.loads(p.read_text(encoding='utf-8'));a=m['accession']
            if a not in ALLOWED or a in src or m['license']!='CC0' or m['publish_enabled'] is not False: raise ValueError('SOURCE_GATE')
            b=(p.parent/'original.jpg').read_bytes()
            if sha(b)!=m['sha256']: raise ValueError('ORIGINAL_HASH')
            src[a]=(m,b)
    photos={}
    for root in packages:
        root=Path(root);manifest=json.loads((root/'manifest.json').read_text(encoding='utf-8'))
        if manifest['publish_enabled'] is not False:raise ValueError('RELEASE_GATE')
        for m in manifest['items']:
            a=m['accession']
            if a not in src or a in photos or m['license']!='CC0' or m['source_sha256']!=src[a][0]['sha256'] or m['publish_enabled'] is not False:raise ValueError('PHOTO_GATE')
            if m['image']!=a+'.jpg':raise ValueError('IMAGE_NAME')
            b=(root/m['image']).read_bytes()
            if sha(b)!=m['sha256']:raise ValueError('PHOTO_HASH')
            caption=(root/(a+'.txt')).read_text(encoding='utf-8')
            photos[a]=(m,b,caption)
    if set(src)!=ALLOWED or set(photos)!=ALLOWED:raise ValueError('INCOMPLETE_BATCH')
    return src,photos

def main():
    p=argparse.ArgumentParser();p.add_argument('--sources',nargs=2,required=True);p.add_argument('--packages',nargs=2,required=True);p.add_argument('--receipt',required=True);a=p.parse_args()
    src,photos=collect(a.sources,a.packages)
    token=os.environ.get('IMAGE_R2_TOKEN','')
    if not token:raise RuntimeError('STORAGE_CREDENTIAL_MISSING')
    s=requests.Session();s.headers['Authorization']='Bearer '+token;check_domains(s)
    records=[]
    for accession in sorted(src):
        m,original=src[accession];photo,derivative,caption=photos[accession]
        refs={}
        for name,data in [('original',original),('photo',derivative)]:
            h=sha(data);key=f'image-studio/v1/cc0/{accession}/{name}-{h}.jpg'
            result=store(s,data,key,'image/jpeg');refs[name]={'key':key,'sha256':h,'bytes':len(data),'readback':result}
        rec={'accession':accession,'title':photo['title'],'artist':photo['artist'],'source':photo['source'],'license':'CC0','photo_dimensions':[photo['width'],photo['height']],'color':photo['color'],'caption_draft':caption,'objects':refs,'status':'HOLD_VISUAL_EDITORIAL_QA','publish_enabled':False}
        records.append(rec);print('ARCHIVED_WORK',accession,flush=True)
    # Stable content-addressed catalogue: omit write-vs-reuse status from stored catalogue.
    stable=json.loads(json.dumps(records))
    for rec in stable:
        for value in rec['objects'].values():value.pop('readback')
    payload=json.dumps({'schema':'image-studio-private-index-v1','publish_enabled':False,'approved':0,'items':stable},ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()
    key=f'image-studio/v1/index/{sha(payload)}.json'
    status=store(s,payload,key,'application/json')
    receipt={'schema':'image-studio-private-receipt-v1','works':len(records),'verified_media_objects':2*len(records),'catalogue_key':key,'catalogue_sha256':sha(payload),'catalogue_readback':status,'publish_enabled':False,'items':records}
    Path(a.receipt).write_text(json.dumps(receipt,indent=2,ensure_ascii=False),encoding='utf-8')
    print('ARCHIVE_VERIFIED',len(records),'works',2*len(records),'media objects and index',flush=True)
if __name__=='__main__':main()
