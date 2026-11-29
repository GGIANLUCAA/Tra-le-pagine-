"""Native Meta read-only evidence collector for the V3 worker.

No POST, upload, deletion, credentials on disk, or inferred successful writes.
Canonical work IDs and aliases must come from the approved catalog.
Do not pass signed CDN URLs or raw tokens into receipts.
"""
import json
import re
import unicodedata
from datetime import datetime
from tools.meta_page_auth_v3 import resolve_page_token, _get, _pages, PAGE_ID
from tools.meta_reels_gate_v3 import timestamp

def norm(value):
    s=unicodedata.normalize("NFKC",str(value or "")).casefold()
    return " ".join(re.findall(r"\w+",s))

def contains(haystack,needle):
    return bool(needle and " "+needle+" " in " "+haystack+" ")

class NativeRead:
    def __init__(self, version, token, get=_get, pages=_pages):
        self.version,self._token,self._get,self._pages=version,token,get,pages
    @classmethod
    def connect(cls):
        version,token,_=resolve_page_token()
        return cls(version,token)
    def get(self, path,fields):
        return self._get(self.version,path,self._token,{"fields":fields})
    def edge(self,edge,fields):
        return list(self._pages(self.version,PAGE_ID+"/"+edge,self._token,fields))
    def inventory(self):
        # Entire paginated edges, including posts published outside this worker.
        return {
            "published_posts":self.edge("published_posts","id,message,created_time"),
            "scheduled_posts":self.edge("scheduled_posts","id,message,scheduled_publish_time"),
            "video_reels":self.edge("video_reels","id,title,description"),
        }
    def reconcile(self,work,inventory=None):
        inv=self.inventory() if inventory is None else inventory
        aliases=work.get("title_aliases")
        artist=norm(work.get("artist"))
        known=set(str(x) for x in work.get("known_ids",[]))
        if not artist or not isinstance(aliases,list) or not aliases or any(not norm(x) for x in aliases):
            raise ValueError("CANONICAL_ALIASES_REQUIRED")
        aliases=[norm(x) for x in aliases]
        result={}
        for edge in ("published_posts","scheduled_posts","video_reels"):
            rows=inv[edge]
            matches=[];unknown=[]
            for row in rows:
                rid=str(row.get("id",""))
                msg=norm(" ".join(str(row.get(k,"")) for k in ("title","description","message")))
                if not rid: raise ValueError("MISSING_NATIVE_ID")
                if rid in known or (contains(msg,artist) and any(contains(msg,x) for x in aliases)):
                    matches.append(rid)
                elif not msg:
                    unknown.append(rid)
            result[edge]={"complete":True,"matching_ids":sorted(set(matches)),"unidentified_ids":sorted(set(unknown)),"count":len(rows)}
        return result
    def calendar_slots(self,inventory):
        # An unknown schedule timestamp must fail closed, never become slot zero.
        return [timestamp(x["scheduled_publish_time"]) for x in inventory["scheduled_posts"]]
    def published_identity(self,vid,pid):
        if not re.fullmatch(r"\d+",vid) or not re.fullmatch(PAGE_ID+r"_\d+",pid):
            raise ValueError("NATIVE_ID_INVALID")
        v=self.get(vid,"id,from,published,status,length,title,description,privacy,permalink_url")
        p=self.get(pid,"id,is_published,created_time,message,permalink_url,privacy,is_hidden,is_expired")
        st=v.get("status") or {}
        pub=st.get("publishing_phase") or {}
        copy=st.get("copyright_check_status") or {}
        return {"video_id":str(v.get("id","")),"post_id":str(p.get("id","")),
                "owner_page":str(v.get("from",{}).get("id","")),
                "native_published":v.get("published") is True and p.get("is_published") is True and pub.get("publish_status")=="published",
                "processing_complete":st.get("processing_phase",{}).get("status")=="complete",
                "publishing_complete":pub.get("status")=="complete",
                "copyright_no_match":copy.get("status")=="complete" and copy.get("matches_found") is False,
                "duration":v.get("length"),"title":v.get("title"),"caption":p.get("message"),
                "caption_video_agrees":v.get("description")==p.get("message"),
                "privacy":p.get("privacy",{}).get("value") if p.get("privacy",{}).get("value")==v.get("privacy",{}).get("value") else None,
                "hidden":p.get("is_hidden"),"expired":p.get("is_expired"),
                "permalink":p.get("permalink_url"),"created_time":p.get("created_time")}
