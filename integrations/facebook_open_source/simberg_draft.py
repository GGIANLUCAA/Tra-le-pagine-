"""One authorized Simberg draft only; GraphPost upload and Facebook MCP read audit.
No scheduling, public publishing, deletions, or automatic retries of writes.
"""
import hashlib, json, os, re, time, io
from pathlib import Path
from urllib.parse import urlparse
import requests, httpx
from PIL import Image, ImageOps, ImageChops, ImageStat
from graphpost.graph import Graph, GraphError, GRAPH_VIDEO
from graphpost.facebook import Facebook
from facebook_mcp import FacebookGraphAPI
from adapter import read_audit
PAGE="1510949542095441"
CAPTION="""Tre scheletri che si prendono cura dei fiori. Sicuramente una delle rappresentazioni della morte più particolari che abbia mai visto.

Hugo Simberg dipinse quest'opera nel 1896. La cosa curiosa è che, nonostante il soggetto, il quadro trasmette quasi tranquillità.

A voi che sensazione lascia?

🎨 The Garden of Death (1896) — Hugo Simberg | Finnish National Gallery, Helsinki.
Riproduzione dell'opera: pubblico dominio, Wikimedia Commons (https://commons.wikimedia.org/wiki/File:Hugo_Simberg_-_The_Garden_of_Death_-_Google_Art_Project.jpg).
Foto dell'ambiente: Daniel Naber, CC BY 4.0, adattata (https://commons.wikimedia.org/wiki/File:Museum_Barberini_Innenraum_leer.jpg ; https://creativecommons.org/licenses/by/4.0/). Scenografia editoriale, non allestimento originale del museo. Voce narrante sintetica.

#HugoSimberg #DarkArt #Simbolismo #StoriaDellArte #ArtVision"""
STAGE=Path("stage")
RECEIPT=Path("draft-receipt.json")
rec={"state":"PREFLIGHT","page_id":PAGE,"public_publish_requested":False}
def save(state):
    rec["state"]=state
    RECEIPT.write_text(json.dumps(rec,indent=2))
    print("DRAFT_STATE",state,flush=True)
def stop(state):
    save(state)
    raise SystemExit(1)
def sha(path):
    with path.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def run():
    save("PREFLIGHT")
    if sha(STAGE/"reel.mp4")!="571514c40f7a7c67d76634b1cd1ffefa85b7787ab1811ae7dba9084f500a7071" or sha(STAGE/"cover.jpg")!="15f1b48a363f003105fdc93fa8e7d814592a4e7dafa0034729b8a53177216515":
        stop("HASH_MISMATCH")
    u=os.environ.get("META_USER_ACCESS_TOKEN2","")
    version=os.environ.get("META_GRAPH_API_VERSION","")
    if not u or os.environ.get("META_PAGE_ID")!=PAGE or not re.fullmatch(r"v\d+\.\d+",version):stop("META_CONFIG_MISSING")
    base=f"https://graph.facebook.com/{version}/"
    def get(path,token,params):
        try:
            q=requests.get(base+path,params=params,headers={"Authorization":"Bearer "+token},timeout=35,allow_redirects=False)
            a=q.json()
            if not q.ok or not isinstance(a,dict) or "error" in a:
                e=a.get("error",{}) if isinstance(a,dict) else {}
                print("READ_ERROR",path,q.status_code,e.get("code"),flush=True)
                return None
            return a
        except (requests.RequestException,ValueError):return None
    a=get("me/accounts",u,{"fields":"id,access_token","limit":100})
    rows=[x for x in (a or {}).get("data",[]) if str(x.get("id"))==PAGE]
    if len(rows)!=1 or not rows[0].get("access_token"):stop("PAGE_TOKEN_UNAVAILABLE")
    p=rows[0]["access_token"];print("::add-mask::"+p,flush=True)
    if str((get("me",p,{"fields":"id"}) or {}).get("id"))!=PAGE:stop("PAGE_MISMATCH")
    fragments=("hugo simberg","garden of death")
    try:
        audit=read_audit(FacebookGraphAPI(page_access_token=p,default_page_id=PAGE,graph_version=version),fragments)
    except Exception as e:
        print("MCP_AUDIT_ERROR",type(e).__name__,flush=True);stop("MCP_AUDIT_UNVERIFIED")
    if audit["scheduled_matches"] or audit["recent_matches"] or audit["scheduled_cap_reached"] or audit["recent_cap_reached"]:stop("DUPLICATE_OR_AUDIT_LIMIT")
    print("MCP_SCHEDULED_AND_RECENT_CLEAR",flush=True)
    def scan(edge,fields,extra=None):
        cursor=None;out=[]
        for _ in range(20):
            params={"fields":fields,"limit":100,**(extra or {})}
            if cursor:params["after"]=cursor
            j=get(PAGE+"/"+edge,p,params)
            if j is None or not isinstance(j.get("data"),list):return None
            out.extend(j["data"]);paging=j.get("paging",{})
            if not paging.get("next"):return out
            cursor=paging.get("cursors",{}).get("after")
            if not cursor:return None
        return None
    for edge,fields,extra in (("published_posts","id,message",None),("scheduled_posts","id,message",None),("promotable_posts","id,message,is_published,attachments{target{id},type}",{"is_published":"false"}),("videos","id,title,description",None)):
        found=scan(edge,fields,extra)
        if found is None:stop("DUPLICATE_SCAN_INCOMPLETE_"+edge)
        for row in found:
            label=" ".join(str(row.get(k,"")) for k in ("message","title","description")).casefold()
            if any(f in label for f in fragments):
                rec["existing_id"]=str(row.get("id",""));stop("DUPLICATE_FOUND_"+edge)
    save("DUPLICATE_CHECK_PASS")
    class DraftGraph(Graph):
        def post(self,path,data=None,files=None,host=None):
            if path!=PAGE+"/videos" or host!=GRAPH_VIDEO or (data or {}).get("published") is not False or set(files or {})!={"source","thumb"}:
                raise RuntimeError("Write outside one explicit draft blocked")
            if rec.get("write_attempted"):raise RuntimeError("Second write blocked")
            rec["write_attempted"]=True;save("DRAFT_WRITE_REQUEST")
            return super().post(path,{**data,"unpublished_content_type":"DRAFT"},files=files,host=host)
    with httpx.Client(timeout=httpx.Timeout(60,read=150,write=150),follow_redirects=False) as hc:
        g=DraftGraph(p,version=version,client=hc)
        f=Facebook(g,PAGE)
        spec={"kind":"video","video":str(STAGE/"reel.mp4"),"cover_image":str(STAGE/"cover.jpg"),"title":"The Garden of Death — Hugo Simberg","caption":CAPTION,"duration_s":118.9}
        try:a=f.publish(spec,draft=True)
        except GraphError as e:
            print("GRAPHPOST_ERROR",e.status,e.code,e.subcode,flush=True);stop("DRAFT_WRITE_UNCONFIRMED_NO_RETRY")
        except Exception as e:
            print("GRAPHPOST_ERROR",type(e).__name__,flush=True);stop("DRAFT_WRITE_UNCONFIRMED_NO_RETRY")
    vid=str(a.get("id",""))
    if not vid.isdecimal():stop("DRAFT_ID_UNCONFIRMED_NO_RETRY")
    rec["video_id"]=vid;save("DRAFT_UPLOAD_ACCEPTED")
    original=Image.open(STAGE/"cover.jpg").convert("RGB")
    def compare(uri):
        try:
            q=urlparse(uri);host=q.hostname or ""
            if q.scheme!="https" or not any(host==d or host.endswith("."+d) for d in ("fbcdn.net","fbsbx.com","facebook.com")):return None
            r=requests.get(uri,timeout=15,allow_redirects=False)
            if r.status_code!=200 or len(r.content)>10000000:return None
            im=Image.open(io.BytesIO(r.content)).convert("RGB")
            if abs(im.width/im.height-9/16)>.08:return None
            return round(sum(ImageStat.Stat(ImageChops.difference(ImageOps.fit(original,(108,192)),ImageOps.fit(im,(108,192)))).mean)/3,2)
        except (requests.RequestException,ValueError,OSError):return None
    for _ in range(12):
        stat=get(vid,p,{"fields":"id,status"})
        thumbs=get(vid+"/thumbnails",p,{"fields":"id,is_preferred,uri,width,height","limit":100})
        status=(stat or {}).get("status",{}).get("video_status")
        selected=[x for x in (thumbs or {}).get("data",[]) if x.get("is_preferred") is True]
        score=compare(selected[0].get("uri","")) if len(selected)==1 else None
        rec["video_status"]=status;rec["cover_mae"]=score
        if status=="ready" and score is not None and score<=8:
            save("COVER_AND_PROCESSING_VERIFIED");break
        time.sleep(5)
    else:stop("DRAFT_ACCEPTED_COVER_OR_PROCESSING_UNVERIFIED_NO_RETRY")
    drafts=scan("promotable_posts","id,message,is_published,attachments{target{id},type}",{"is_published":"false"})
    if drafts is None:stop("DRAFT_VISIBILITY_UNVERIFIED_NO_RETRY")
    matching=[x for x in drafts if x.get("is_published") is False and any(str(t.get("target",{}).get("id"))==vid for t in x.get("attachments",{}).get("data",[]))]
    if len(matching)!=1:stop("DRAFT_VISIBILITY_UNVERIFIED_NO_RETRY")
    rec["post_id"]=str(matching[0]["id"]);save("DRAFT_VERIFIED_NOT_SCHEDULED")
if __name__=="__main__":
    try:run()
    except SystemExit:raise
    except Exception as e:
        print("UNEXPECTED",type(e).__name__,flush=True);stop("HOLD_NO_AUTOMATIC_RETRY")
