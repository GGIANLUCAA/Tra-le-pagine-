"""Recover known CMA CC0 image originals; local outputs are candidates only."""
import argparse, hashlib, io, json, re
from pathlib import Path
from urllib.parse import urlparse
import requests
from PIL import Image

PILOT = ('1958.39','1915.721','1945.350','1980.250')
API = 'https://openaccess-api.clevelandart.org/api/artworks/'
CDN = 'openaccess-cdn.clevelandart.org'
MAX_BYTES = 25 * 1024 * 1024


def fetch(accession, out, session=requests):
    if accession not in PILOT + ('1927.1984','1925.802','1929.874'): raise ValueError('ACCESSION_NOT_ALLOWLISTED')
    r=session.get(API+accession,timeout=30,allow_redirects=False)
    if r.status_code != 200: raise ValueError('METADATA_UNAVAILABLE')
    record=r.json()['data']
    if record.get('accession_number') != accession or str(record.get('share_license_status','')).upper() != 'CC0':
        raise ValueError('IDENTITY_OR_LICENSE_UNVERIFIED')
    url=record['images']['print']['url']; u=urlparse(url)
    if u.scheme!='https' or u.netloc!=CDN: raise ValueError('UNTRUSTED_IMAGE_HOST')
    with session.get(url,timeout=(15,60),stream=True,allow_redirects=False) as response:
        if response.status_code!=200: raise ValueError('IMAGE_UNAVAILABLE')
        b=bytearray()
        for chunk in response.iter_content(65536):
            b.extend(chunk)
            if len(b)>MAX_BYTES: raise ValueError('IMAGE_TOO_LARGE')
    with Image.open(io.BytesIO(b)) as im:
        if im.format!='JPEG' or min(im.size)<480: raise ValueError('IMAGE_FORMAT_OR_SIZE')
        size=im.size;im.load()
    dest=Path(out)/accession;dest.mkdir(parents=True,exist_ok=False)
    (dest/'original.jpg').write_bytes(b)
    meta={'accession':accession,'title':record.get('title'),'creators':record.get('creators'),'date':record.get('creation_date'),'source':API+accession,'image_url':url,'license':'CC0','sha256':hashlib.sha256(b).hexdigest(),'width':size[0],'height':size[1],'status':'HOLD_VISUAL_EDITORIAL_QA','publish_enabled':False}
    (dest/'manifest.json').write_text(json.dumps(meta,indent=2,ensure_ascii=False),encoding='utf-8')
    return meta

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('out',type=Path);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    for accession in PILOT:
        try: print(json.dumps(fetch(accession,a.out),ensure_ascii=False))
        except Exception as e: print(json.dumps({'accession':accession,'status':'HOLD','error_type':type(e).__name__}));continue
