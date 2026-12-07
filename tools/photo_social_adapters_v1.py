"""Private photo release adapters. No CLI, scheduler, or automatic execution.
Native writes may only be reached by an approved release runner.
GitHub CAS uses per-work files and a shared page-lock file. All page writers
must participate in the same lock before it is considered cross-format safe.
"""
import base64
import hashlib
import json
import re
import secrets
import time
from urllib.parse import quote, urlencode
from urllib.request import Request, build_opener
from urllib.error import HTTPError, URLError
from tools.meta_page_auth_v3 import NoRedirect, _get, _pages, PAGE_ID
from tools.photo_social_release_v1 import Hold, require, numeric_id, native_post_id, upload_fields, schedule_fields

class GitHubCAS:
    def __init__(self, token, branch, prefix="queue/photo-social-runtime/v1"):
        require(bool(token) and bool(branch),"STORE_CONFIG")
        require(bool(re.fullmatch(r"[A-Za-z0-9_/-]+",prefix)),"STORE_PREFIX")
        self.token=token;self.branch=branch;self.prefix=prefix
    def _url(self,key):
        require(bool(re.fullmatch(r"[a-z0-9_-]{1,120}",key)),"STORE_KEY")
        return "https://api.github.com/repos/GGIANLUCAA/Tra-le-pagine-/contents/"+quote(self.prefix+"/"+key+".json",safe="/")
    def _call(self,key,method,body=None):
        url=self._url(key)
        if method=="GET":url+="?"+urlencode({"ref":self.branch})
        req=Request(url,data=None if body is None else json.dumps(body).encode(),method=method,headers={"Authorization":"Bearer "+self.token,"Accept":"application/vnd.github+json","X-GitHub-Api-Version":"2022-11-28","Content-Type":"application/json","Cache-Control":"no-cache, no-store","Pragma":"no-cache"})
        try:
            with build_opener(NoRedirect()).open(req,timeout=20) as r:
                return json.loads(r.read(1000001))
        except HTTPError as e:
            if method=="GET" and e.code==404:return None
            if method=="PUT" and e.code in (409,422):return None
            raise Hold("STORE_HTTP_"+str(e.code)) from None
        except (URLError,OSError,ValueError):raise Hold("STORE_UNAVAILABLE") from None
    def read(self,key):
        v=self._call(key,"GET")
        if v is None:return None,None
        require(v.get("encoding")=="base64" and isinstance(v.get("sha"),str),"STORE_FORMAT")
        return json.loads(base64.b64decode(v["content"])),v["sha"]
    def get(self,key):return self.read(key)[0]
    def _put(self,key,value,sha=None):
        b={"branch":self.branch,"message":"Photo control state "+key,"content":base64.b64encode(json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode()).decode()}
        if sha:b["sha"]=sha
        return self._call(key,"PUT",b) is not None
    def _readback(self,key,value):
        # Bounded reads only after an acknowledged PUT; never repeat a PUT.
        for delay in (0,.4,1,2):
            if delay:time.sleep(delay)
            if self.get(key)==value:return True
        return False
    def reserve(self,key,value):
        if self.read(key)[1] is not None:return False
        return self._put(key,value) and self._readback(key,value)
    def transition(self,key,expected,new):
        old,sha=self.read(key)
        if sha is None or old!=expected:return False
        return self._put(key,new,sha) and self._readback(key,new)

class PageLock:
    """No automatic expiry or lock stealing. A crash requires reconciliation."""
    def __init__(self,store,owner):
        self.store=store;self.owner=owner;self.nonce=secrets.token_hex(16)
        self.key="page-"+PAGE_ID+"-lock";self.record=None
    def acquire(self):
        old=self.store.get(self.key)
        new={"state":"held","page_id":PAGE_ID,"owner":self.owner,"nonce":self.nonce}
        if old is None:ok=self.store.reserve(self.key,new)
        elif old.get("state")=="released":ok=self.store.transition(self.key,old,new)
        else:return False
        if ok:self.record=new
        return bool(ok)
    def held(self,page):
        return page==PAGE_ID and self.record is not None and self.store.get(self.key)==self.record
    def release(self):
        require(self.held(PAGE_ID),"LOCK_NOT_OWNED")
        ok=self.store.transition(self.key,self.record,{**self.record,"state":"released"})
        if ok:self.record=None
        return ok

def multipart(fields,blob):
    boundary="vv-"+secrets.token_hex(24)
    parts=[]
    for k,v in fields.items():
        require(bool(re.fullmatch(r"[a-z_]+",k)),"MULTIPART_FIELD")
        parts.append(("--"+boundary+"\r\nContent-Disposition: form-data; name=\""+k+"\"\r\n\r\n"+v+"\r\n").encode())
    parts.extend([("--"+boundary+"\r\nContent-Disposition: form-data; name=\"source\"; filename=\"photo.jpg\"\r\nContent-Type: image/jpeg\r\n\r\n").encode(),blob,("\r\n--"+boundary+"--\r\n").encode()])
    return b"".join(parts),"multipart/form-data; boundary="+boundary

class NativePhotoTransport:
    def __init__(self,version,token):
        require(bool(re.fullmatch(r"v\d+\.\d+",version)) and bool(token),"NATIVE_CONFIG")
        self.version=version;self.token=token
    def _post(self,edge,body,ctype):
        require(edge in ("photos","feed"),"NATIVE_EDGE")
        req=Request("https://graph.facebook.com/"+self.version+"/"+PAGE_ID+"/"+edge,data=body,method="POST",headers={"Authorization":"Bearer "+self.token,"Content-Type":ctype,"Accept":"application/json"})
        try:
            with build_opener(NoRedirect()).open(req,timeout=35) as r:
                v=json.loads(r.read(1000001))
            require(isinstance(v,dict) and "error" not in v,"NATIVE_RESPONSE")
            return v
        except HTTPError as e:raise Hold("NATIVE_HTTP_"+str(e.code)) from None
        except (URLError,OSError,ValueError):raise Hold("NATIVE_OUTCOME_UNKNOWN") from None
    def upload_private(self,blob):
        require(isinstance(blob,bytes) and 0<len(blob)<=8000000 and blob.startswith(b"\xff\xd8"),"JPEG_REQUIRED")
        body,ctype=multipart(upload_fields(),blob)
        v=self._post("photos",body,ctype)
        require(numeric_id(v.get("id")),"PHOTO_ID_UNCONFIRMED")
        return v["id"]
    def schedule(self,photo_id,message,unix):
        fields=schedule_fields(photo_id,message,unix)
        v=self._post("feed",urlencode(fields).encode(),"application/x-www-form-urlencoded")
        require(native_post_id(v.get("id")),"POST_ID_UNCONFIRMED")
        return v["id"]
    def confirm(self,post_id,photo_id,message,unix):
        require(native_post_id(post_id) and numeric_id(photo_id),"READBACK_ID")
        rows=list(_pages(self.version,PAGE_ID+"/scheduled_posts",self.token,"id,message,scheduled_publish_time"))
        exact=[x for x in rows if x.get("id")==post_id]
        if len(exact)!=1 or exact[0].get("message")!=message or str(exact[0].get("scheduled_publish_time"))!=str(unix):return False
        v=_get(self.version,post_id,self.token,{"fields":"id,message,is_published,scheduled_publish_time,attachments{target,type,subattachments}"})
        if v.get("id")!=post_id or v.get("is_published") is not False or v.get("message")!=message or str(v.get("scheduled_publish_time"))!=str(unix):return False
        attachments=(v.get("attachments") or {}).get("data",[])
        # Fail closed if Meta does not expose the attachment identity.
        return len(attachments)==1 and str((attachments[0].get("target") or {}).get("id"))==photo_id
