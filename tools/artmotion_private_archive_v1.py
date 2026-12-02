"""Archive exact ArtMotion producer ZIPs, not editorial approval or publication."""
import hashlib, io, json, os, re, sys, urllib.parse, zipfile
from pathlib import Path
from tools.artvision_private_r2_stage_v1 import API, Hold, require, sha

MAX_ZIP=90*1024*1024
BASE_FILES={'PLAN.json','RECEIPT.json','RESULT.json','SOURCE.jpg','ORIGINAL.mp4','QA_CONTACT.jpg','QUEUE_STATUS.json'}
def verify(data, meta, run_id):
    require(type(run_id) is int and run_id>0,'RUN_ID')
    require(meta.get('name')=='ARTMOTION_BANK_'+str(run_id),'ARTIFACT_NAME')
    require(meta.get('expired') is False and meta.get('workflow_run',{}).get('id')==run_id,'ARTIFACT_RUN')
    digest=meta.get('digest','')
    require(isinstance(digest,str) and re.fullmatch(r'sha256:[a-f0-9]{64}',digest) is not None,'ARTIFACT_DIGEST_MISSING')
    require(0<len(data)<=MAX_ZIP and len(data)==meta.get('size_in_bytes') and sha(data)==digest[7:],'ARTIFACT_INTEGRITY')
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        names=z.namelist()
        require(len(names)==len(set(names)),'DUPLICATE_MEMBER')
        if set(names) <= {'QUEUE_STATUS.json','CADENCE_STATUS.json'}:
            require(bool(names) and sum(x.file_size for x in z.infolist())<=65536,'STATUS_SIZE')
            require(z.testzip() is None,'ZIP_CRC')
            return None
        # Exact pre-queue-status legacy package only; no relaxation for future runs.
        legacy_meadow=(run_id==46837123724 and meta.get('id')==15582367707 and digest=='sha256:8df6eb83a186faed14f4746062e5d1464fc8d23fc8178ab2a4ceff5112c7efda' and set(names)==(BASE_FILES-{'QUEUE_STATUS.json'})|{'AWAKENING.mp4'})
        require(legacy_meadow or set(names) in (BASE_FILES,BASE_FILES|{'AWAKENING.mp4'}),'INCOMPLETE_OR_UNEXPECTED_PACKAGE')
        require(sum(x.file_size for x in z.infolist())<=200*1024*1024 and all(0<x.file_size<=100*1024*1024 for x in z.infolist()),'ZIP_SIZE')
        require(z.testzip() is None,'ZIP_CRC')
        def read_json(name):
            require(z.getinfo(name).file_size<=65536,'JSON_SIZE')
            return json.loads(z.read(name))
        p,r=read_json('PLAN.json'),read_json('RECEIPT.json')
        require(r==read_json('RESULT.json'),'RECEIPT_RESULT_MISMATCH')
        key=p.get('key')
        require(isinstance(key,str) and re.fullmatch(r'[a-z0-9][a-z0-9-]{0,59}',key) is not None,'INVALID_KEY')
        require(r.get('run_id')==str(run_id) and r.get('artifact_name')==meta['name'],'RECEIPT_RUN')
        require(r.get('status')=='video_collected' and r.get('technical_decode')=='PASS' and r.get('paid_post_count')==1,'UNCONFIRMED_COLLECTION')
        require(r.get('title')==p.get('title') and r.get('family_id')==p.get('family_id'),'PLAN_IDENTITY')
        require(sha(json.dumps(p,sort_keys=True).encode())==r.get('plan_sha256'),'PLAN_HASH')
        require(sha(z.read('SOURCE.jpg'))==p.get('crop_sha256')==r.get('source_sha256'),'SOURCE_HASH')
        require(sha(z.read('ORIGINAL.mp4'))==r.get('original_sha256'),'RAW_HASH')
        if 'AWAKENING.mp4' in names:
            require(sha(z.read('AWAKENING.mp4'))==r.get('preview_sha256') and r.get('preview_status')=='DECODE_PASS_VISUAL_REVIEW_PENDING','PREVIEW_HASH')
        else:
            require(r.get('preview_status')=='HOLD_SOURCE_ALIGNMENT' and not r.get('preview_sha256'),'PREVIEW_MISSING')
        return key

def private(api):
    require(api.metadata('domains/managed').get('enabled') is False and api.metadata('domains/custom').get('domains')==[],'BUCKET_PRIVACY_NOT_VERIFIED')
def archive(api,data,meta,run_id,allow_create=False):
    key=verify(data,meta,run_id)
    if key is None:return {'status':'NO_NEW_CLIP','source_run':run_id,'new_generations':0}
    private(api)
    digest=sha(data)
    object_key='artmotion/archive/'+key+'/'+digest+'.zip'
    path='objects/'+object_key
    status,existing=api.request(path,limit=len(data))
    created=False
    if status==200:require(existing==data,'EXISTING_OBJECT_MISMATCH')
    elif status==404:
        require(allow_create,'READBACK_ONLY_OBJECT_MISSING')
        listing=api.metadata('objects?'+urllib.parse.urlencode({'prefix':object_key,'per_page':20}))
        rows=listing if isinstance(listing,list) else listing.get('objects') if isinstance(listing,dict) else None
        require(isinstance(rows,list) and not rows,'OBJECT_EXISTENCE_AMBIGUOUS')
        status,reply=api.request(path,'PUT',data)
        require(status==200,'PUT_UNCONFIRMED_NO_RETRY')
        require(json.loads(reply).get('success') is True,'PUT_UNCONFIRMED_NO_RETRY')
        created=True
    else:raise Hold('OBJECT_READ_HTTP_'+str(status))
    status,actual=api.request(path,limit=len(data))
    require(status==200 and actual==data,'READBACK_MISMATCH')
    private(api)
    return {'status':'PRIVATE_ARCHIVE_VERIFIED','key':key,'source_run':run_id,'source_artifact':meta['id'],'bytes':len(data),'sha256':digest,'created':created,'bucket_public':False,'editorial_status':'CANDIDATE','new_generations':0,'meta_writes':0,'site_publication':False}

def main():
    run_id=int(sys.argv[1])
    meta=json.loads(Path('archive-input-meta.json').read_text())
    data=Path('archive-input.zip').read_bytes()
    token=os.environ.get('ARTVISION_CLOUDFLARE_API_TOKEN','').strip()
    require(bool(token) and '\n' not in token,'EXISTING_SECRET_NOT_PRESENT')
    print('::add-mask::'+token,flush=True)
    receipt=archive(API(token),data,meta,run_id,allow_create=sys.argv[2]=='create')
    Path('archive-receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
    print(json.dumps(receipt))
if __name__=='__main__':
    try:main()
    except Hold as exc:print('ARTMOTION_ARCHIVE_HOLD',str(exc),flush=True);sys.exit(1)
    except Exception as exc:print('ARTMOTION_ARCHIVE_HOLD',type(exc).__name__,flush=True);sys.exit(1)
