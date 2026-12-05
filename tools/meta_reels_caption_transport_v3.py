"""Candidate private draft caption transport; no publication or automatic retry.
Requires a durable external journal (claim/ack/acknowledged) and an independently
verified private draft with exact media receipt. No live coordinator wiring yet.
"""
from pathlib import Path
import hashlib,re
from tools.meta_reels_captions_v3 import LOCALES,manifest_ok,validate_bundle
from tools.meta_reels_worker_v3 import Hold
from tools.meta_reels_gate_v3 import PAGE

class CaptionTransport:
    def __init__(self,reader,http,token,journal,enabled=False):
        if not re.fullmatch(r"v\d+\.\d+",reader.version):raise Hold("VERSION_INVALID")
        self.reader,self.http,self._token,self.journal=reader,http,token,journal
        self.base="https://graph.facebook.com/"+reader.version+"/"
        self.enabled=enabled is True

    def _private(self,vid,m,receipt):
        if not self.enabled or m.get("owner_authorized") is not True or m.get("page_id")!=PAGE:
            raise Hold("CAPTION_WRITE_DISABLED")
        if not isinstance(vid,str) or not vid.isdecimal() or not manifest_ok(m):
            raise Hold("CAPTION_TARGET_HOLD")
        if receipt.get("video_id")!=vid or receipt.get("sha256")!=m.get("export_sha256") or receipt.get("exact_upload_verified") is not True:
            raise Hold("CAPTION_MEDIA_RECEIPT_HOLD")
        row=self.reader.get(vid,"id,from,published,status")
        if str(row.get("id"))!=vid or str(row.get("from",{}).get("id"))!=PAGE or row.get("published") is not False:
            raise Hold("CAPTION_PRIVATE_DRAFT_REQUIRED")
        pub=row.get("status",{}).get("publishing_phase",{})
        if pub.get("publish_status") in ("published","scheduled"):
            raise Hold("CAPTION_PRIVATE_DRAFT_REQUIRED")

    def upload(self,vid,m,receipt,root,duration_ms,observed_locales):
        # Caller must independently list all native captions first. Existing
        # captions without exact durable ack are not overwritten or deleted.
        validate_bundle(root,m,duration_ms)
        if not isinstance(observed_locales,list) or len(observed_locales)!=len(set(observed_locales)) or not set(observed_locales)<=set(LOCALES):
            raise Hold("CAPTION_INVENTORY_HOLD")
        for loc in LOCALES:
            self._private(vid,m,receipt)
            sha=m["subtitle_sha256"][loc]
            if loc in observed_locales:
                if self.journal.acknowledged(vid,loc,sha) is not True:raise Hold("CAPTION_EXISTING_UNRECONCILED")
                continue
            if self.journal.acknowledged(vid,loc,sha) is True:raise Hold("CAPTION_READBACK_MISSING")
            raw=(Path(root)/"subtitles"/("reel."+loc+".srt")).read_bytes()
            if hashlib.sha256(raw).hexdigest()!=sha:raise Hold("CAPTION_HASH_HOLD")
            if self.journal.claim(vid,loc,sha) is not True:raise Hold("CAPTION_INTENT_ALREADY_EXISTS")
            try:
                response=self.http.post(self.base+vid+"/captions",
                    headers={"Authorization":"Bearer "+self._token},
                    # Native Meta success 47506916881 and 47513448866: plain SRT
                    # multipart with explicit locale; x-subrip failed HTTP 400.
                    data={"default_locale":"it_IT" if loc=="it_IT" else "none"},
                    files={"captions_file":("reel."+loc+".srt",raw,"text/plain")},
                    timeout=40,allow_redirects=False)
                result=response.json()
            except Exception:raise Hold("CAPTION_WRITE_UNCERTAIN") from None
            if response.status_code!=200 or not isinstance(result,dict) or result.get("success") is not True or "error" in result:
                raise Hold("CAPTION_WRITE_NOT_ACKNOWLEDGED")
            if self.journal.ack(vid,loc,sha) is not True:raise Hold("CAPTION_ACK_UNCONFIRMED")
        # No proof of availability yet: caller must obtain full independent
        # native readback and validate it against this exact video's receipts.
        return "UPLOAD_ACK_ONLY"
