#!/usr/bin/env python3
"""One-off preferred cover for the exact published Friedrich Reel.
Dry-run by default; apply performs one POST, no retry. Receipt has no
token and no CDN URI. Does not publish, reschedule, edit or delete.
"""
import argparse, hashlib, io, json, sys, time
from pathlib import Path
from urllib.parse import urlparse
import requests
from PIL import Image, ImageChops, ImageOps, ImageStat

PAGE_ID="1510949542095441"
POST_ID="122115172059557976"
VIDEO_ID="2465824547583572"
SCHEDULED=None
COVER=Path("assets/covers/friedrich-wanderer-sea-of-fog-20261215.jpg")
SHA="b1b4e4da8a9f394df862363b2365515d0e6a5d1c08349ea4b75ea951863327ac"
receipt={"state":"START","page_id":PAGE_ID,"post_id":POST_ID,"video_id":VIDEO_ID,"scheduled_publish_time":SCHEDULED,"cover_sha256":SHA,"writes":0}
def save(state):
    receipt["state"]=state
    p=Path("stage/friedrich_cover_receipt.json");p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(receipt,ensure_ascii=False,indent=2))
    print("COVER_STATE:",state,flush=True)
def fail(state):
    save(state);raise SystemExit(1)
def main():
    ap=argparse.ArgumentParser();ap.add_argument("--apply",action="store_true");a=ap.parse_args()
    receipt["dry_run"]=not a.apply
    data=COVER.read_bytes();receipt["cover_bytes"]=len(data)
    if hashlib.sha256(data).hexdigest()!=SHA: fail("COVER_SHA_MISMATCH")
    if len(data)>10_000_000: fail("COVER_OVER_10MB")
    try:
        im=Image.open(io.BytesIO(data));fmt=im.format;im.verify();cover=Image.open(io.BytesIO(data)).convert("RGB")
    except Exception: fail("COVER_INVALID")
    if fmt!="JPEG" or cover.size!=(1080,1920): fail("COVER_NOT_JPEG_1080x1920")
    sys.path.insert(0,str(Path(__file__).resolve().parent))
    try:
        from meta_page_auth_v3 import resolve_page_token,MetaAuthError
        version,token,_=resolve_page_token()
    except Exception: fail("PRIMARY_AUTH_BLOCKED")
    base=f"https://graph.facebook.com/{version}/"
    def graph(method,path,**kw):
        try:
            r=requests.request(method,base+path,headers={"Authorization":"Bearer "+token},timeout=35,allow_redirects=False,**kw)
            j=r.json()
        except (requests.RequestException,ValueError): return None,None
        if r.status_code!=200 or "error" in j:
            e=j.get("error",{}) if isinstance(j,dict) else {}
            print("GRAPH_ERROR",path,r.status_code,e.get("code"),e.get("error_subcode"),flush=True)
            return None,r.status_code
        return j,r.status_code
    # Scheduled post may not be readable by bare id; try both forms, but
    # never let an unreadable post substitute for exact video verification.
    post=None
    for pid in (POST_ID,f"{PAGE_ID}_{POST_ID}"):
        post,_=graph("GET",pid,params={"fields":"id,is_published,scheduled_publish_time,attachments{target,media_type,type}"})
        if post: break
    receipt["post_readable"]=bool(post)
    if post:
        receipt["post_is_published"]=post.get("is_published")
        receipt["post_scheduled_publish_time"]=post.get("scheduled_publish_time")
        targets=[str((x.get("target") or {}).get("id","")) for x in post.get("attachments",{}).get("data",[])]
        receipt["attachment_targets"]=targets
        if targets and VIDEO_ID not in targets: fail("POST_VIDEO_MISMATCH")
        if post.get("scheduled_publish_time") not in (None,SCHEDULED): fail("SCHEDULE_MISMATCH_NO_WRITE")
    meta,_=graph("GET",VIDEO_ID,params={"fields":"id,title,description,status,from,published"})
    if not meta or str(meta.get("id"))!=VIDEO_ID: fail("VIDEO_NOT_VERIFIED")
    owner=str((meta.get("from") or {}).get("id",""))
    if owner and owner!=PAGE_ID: fail("VIDEO_NOT_ON_PAGE")
    hay=(str(meta.get("title",""))+" "+str(meta.get("description",""))).lower()
    receipt["title_guard_wanderer"]="wanderer above the sea of fog" in hay
    if "friedrich" not in hay or "wanderer above the sea of fog" not in hay: fail("TITLE_GUARD_MISMATCH")
    status=meta.get("status",{}) or {}
    receipt["video_status"]=status.get("video_status")
    receipt["published_field"]=meta.get("published")
    if status.get("video_status")!="ready": fail("VIDEO_NOT_READY")
    def preferred_mae():
        j,_=graph("GET",VIDEO_ID+"/thumbnails",params={"fields":"id,is_preferred,width,height,uri","limit":100})
        if not j or "data" not in j: return None,None,None
        rows=[x for x in j["data"] if x.get("is_preferred")]
        if len(rows)!=1: return None,len(rows),None
        row=rows[0];uri=row.get("uri","");host=urlparse(uri).hostname or ""
        if urlparse(uri).scheme!="https" or not any(host==d or host.endswith("."+d) for d in ("fbcdn.net","fbsbx.com","facebook.com")):
            return None,1,str(row.get("id",""))
        try:
            r=requests.get(uri,timeout=20,allow_redirects=False)
            if r.status_code!=200 or len(r.content)>10_000_000: return None,1,str(row.get("id",""))
            remote=Image.open(io.BytesIO(r.content)).convert("RGB")
            if abs(remote.width/remote.height-9/16)>0.08: return None,1,str(row.get("id",""))
            mae=round(sum(ImageStat.Stat(ImageChops.difference(ImageOps.fit(cover,(108,192)),ImageOps.fit(remote,(108,192)))).mean)/3,2)
            return mae,1,str(row.get("id",""))
        except (requests.RequestException,OSError,ValueError): return None,1,str(row.get("id",""))
    before,n,tid=preferred_mae();receipt["preferred_count_before"]=n;receipt["before_image_mae"]=before;receipt["preferred_thumbnail_id_before"]=tid
    if n is None: fail("CANNOT_READ_THUMBNAILS")
    if before is not None and before<=8:
        save("ALREADY_VISUAL_MATCH_NO_WRITE");return
    if not a.apply:
        save("DRY_RUN_OK_WOULD_WRITE");return
    receipt["writes"]=1;save("WRITE_REQUEST")
    r,_=graph("POST",VIDEO_ID+"/thumbnails",data={"is_preferred":"true"},files={"source":("cover.jpg",data,"image/jpeg")})
    if not r or not (r.get("id") or r.get("success")): fail("COVER_WRITE_NOT_CONFIRMED_NO_RETRY")
    receipt["thumbnail_return_id"]=str(r.get("id",""));save("COVER_WRITE_ACCEPTED")
    for _ in range(6):
        after,n2,tid2=preferred_mae();receipt["after_image_mae"]=after;receipt["preferred_count_after"]=n2;receipt["preferred_thumbnail_id_after"]=tid2
        if after is not None and after<=8:
            save("PREFERRED_COVER_VISUAL_MATCH");return
        time.sleep(5)
    fail("PREFERRED_RENDER_NOT_VERIFIED_NO_RETRY")
if __name__=="__main__": main()
