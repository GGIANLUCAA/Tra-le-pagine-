"""Candidate Meta write transport. Not wired to any live workflow.

Only a reviewed, durable coordinator may supply a one-time permit.
No automatic retry. No token, signed URL or raw HTTP body in receipts.
The caller must first run the full V3 evidence gates and persist intent.
The transport alone is NOT a publishing engine.
"""
import re
from urllib.parse import urlparse
from tools.meta_reels_gate_v3 import PAGE,timestamp
from tools.meta_reels_worker_v3 import file_check,Hold

class NativeWrite:
    def __init__(self,version,token,http,consume_permit,enabled=False):
        if not re.fullmatch(r"v\d+\.\d+",version):raise Hold("VERSION_INVALID")
        self.base="https://graph.facebook.com/"+version+"/"
        self._token=token;self.http=http;self.consume_permit=consume_permit
        self.enabled=enabled is True
        self._urls={}
    def _permit(self,phase,vid,manifest):
        if not self.enabled or manifest.get("owner_authorized") is not True or manifest.get("page_id")!=PAGE:
            raise Hold("LIVE_WRITE_DISABLED")
        if manifest.get("organic") is not True or any(manifest.get(k) is not False for k in ("boost","crosspost","custom_targeting")):
            raise Hold("UNAUTHORIZED_SETTINGS")
        if manifest.get("ai_disclosure_required") is not False:
            # No documented per-Reel disclosure write has been validated here.
            raise Hold("AI_DISCLOSURE_REQUIRES_SUPPORTED_PATH")
        if self.consume_permit(phase,vid,manifest) is not True:
            raise Hold("DURABLE_SINGLE_USE_INTENT_REQUIRED")
    def _post(self,path,data,files=None):
        try:
            r=self.http.post(self.base+path,headers={"Authorization":"Bearer "+self._token},
                             data=data,files=files,timeout=40,allow_redirects=False)
            j=r.json()
        except Exception:raise Hold("WRITE_OUTCOME_UNCERTAIN") from None
        if not isinstance(j,dict):raise Hold("WRITE_RESPONSE_INVALID")
        if r.status_code!=200 or "error" in j:
            e=j.get("error") or {}
            code=e.get("code",0);sub=e.get("error_subcode",0)
            code=code if type(code) is int else 0
            sub=sub if type(sub) is int else 0
            raise Hold(f"HTTP_{r.status_code}_CODE_{code}_SUB_{sub}")
        return j
    def start(self,m):
        self._permit("START",None,m)
        j=self._post(PAGE+"/video_reels",{"upload_phase":"start"})
        vid=str(j.get("video_id",""));url=j.get("upload_url","")
        u=urlparse(url)
        if not vid.isdecimal() or u.scheme!="https" or u.hostname!="rupload.facebook.com" or u.username or u.password or u.port not in (None,443):
            raise Hold("UPLOAD_TARGET_UNVERIFIED")
        self._urls[vid]=url
        return vid
    def upload(self,vid,path,m):
        if not isinstance(vid,str) or not vid.isdecimal():raise Hold("VIDEO_ID_INVALID")
        file_check(path,m["export_sha256"],m["export_bytes"])
        url=self._urls.get(vid)
        if not url:raise Hold("UPLOAD_URL_NOT_IN_SESSION")
        self._permit("UPLOAD",vid,m)
        # One attempt. A restarted adapter without URL cannot reconstruct it.
        self._urls.pop(vid,None)
        try:
            with open(path,"rb") as f:
                r=self.http.post(url,headers={"Authorization":"OAuth "+self._token,
                    "offset":"0","file_size":str(m["export_bytes"]),"Content-Type":"application/octet-stream"},
                    data=f,timeout=180,allow_redirects=False)
                j=r.json()
        except Exception:raise Hold("UPLOAD_OUTCOME_UNCERTAIN") from None
        if r.status_code!=200 or not isinstance(j,dict) or j.get("success") is not True:raise Hold("UPLOAD_NOT_ACKNOWLEDGED")
        return True
    def cover(self,vid,path,m):
        if not isinstance(vid,str) or not vid.isdecimal():raise Hold("VIDEO_ID_INVALID")
        file_check(path,m["cover_sha256"])
        self._permit("COVER",vid,m)
        with open(path,"rb") as f:
            j=self._post(vid+"/thumbnails",{"is_preferred":"true"},{"source":("cover.jpg",f,"image/jpeg")})
        if not(j.get("success") is True or str(j.get("id","")).isdecimal()):raise Hold("COVER_NOT_ACKNOWLEDGED")
        return True
    def finish(self,vid,m,now):
        if not isinstance(vid,str) or not vid.isdecimal():raise Hold("VIDEO_ID_INVALID")
        if timestamp(m["scheduled_at"])-timestamp(now)<900:raise Hold("SLOT_EXPIRED")
        self._permit("FINISH",vid,m)
        j=self._post(PAGE+"/video_reels",{"upload_phase":"finish","video_id":vid,
            "video_state":"SCHEDULED","scheduled_publish_time":str(timestamp(m["scheduled_at"])),
            "title":m["title"],"description":m["caption"]})
        if j.get("success") is not True:raise Hold("FINISH_NOT_ACKNOWLEDGED")
        return True
