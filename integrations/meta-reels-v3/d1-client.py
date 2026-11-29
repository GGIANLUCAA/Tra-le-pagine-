"""Restricted D1 transport for the isolated Reel ledger. No Meta operations.

Candidate for integration: requires REELS_D1_API_TOKEN in private environment.
Token must be scoped to D1, never committed, logged, or sent elsewhere.
The caller may only issue reviewed parameterized statements; do not expose
this transport to user-controlled SQL or an unauthenticated service.
"""
import json
import os
import re
from urllib.request import Request, build_opener, HTTPRedirectHandler
from urllib.error import HTTPError

class D1Error(RuntimeError): pass
class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs): return None

class D1Client:
    def __init__(self, account, database, token, opener=None):
        if not re.fullmatch(r"[a-f0-9]{32}",account):raise D1Error("ACCOUNT_INVALID")
        if not re.fullmatch(r"[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}",database):raise D1Error("DATABASE_INVALID")
        if not token:raise D1Error("D1_TOKEN_MISSING")
        self.url=f"https://api.cloudflare.com/client/v4/accounts/{account}/d1/database/{database}/query"
        self._token=token
        self.opener=opener or build_opener(NoRedirect())
    @classmethod
    def from_env(cls):
        return cls(os.environ.get("REELS_D1_ACCOUNT",""),os.environ.get("REELS_D1_DATABASE",""),os.environ.get("REELS_D1_API_TOKEN",""))
    def query(self,sql,params=()):
        # Single statement, fixed application SQL. No retries on uncertain response.
        req=Request(self.url,data=json.dumps({"sql":sql,"params":list(params)},allow_nan=False).encode(),
                    headers={"Authorization":"Bearer "+self._token,"Content-Type":"application/json"},method="POST")
        try:
            with self.opener.open(req,timeout=20) as res:
                data=json.loads(res.read(1024*1024))
        except HTTPError as e:raise D1Error("D1_HTTP_"+str(e.code)) from None
        except Exception:raise D1Error("D1_OUTCOME_UNCERTAIN") from None
        if not isinstance(data,dict) or data.get("success") is not True:raise D1Error("D1_QUERY_NOT_CONFIRMED")
        results=data.get("result")
        if not isinstance(results,list) or len(results)!=1 or not isinstance(results[0],dict) or results[0].get("success") is not True or not isinstance(results[0].get("results"),list):raise D1Error("D1_RESULT_INVALID")
        return results[0]["results"]
    def consume_permit(self,page,work,revision,phase):
        if phase not in ("START","UPLOAD","COVER","FINISH") or type(revision) is not int or revision<1:
            raise D1Error("PERMIT_INPUT_INVALID")
        rows=self.query("UPDATE reels_permits SET consumed=1 WHERE page=? AND work=? AND revision=? AND phase=? AND consumed=0 RETURNING phase,consumed",(page,work,revision,phase))
        if not rows:return False
        if rows!=[{"phase":phase,"consumed":1}]:raise D1Error("PERMIT_RESULT_INVALID")
        return True
    def transition(self,page,work,fingerprint,revision,old,new,video=None,post=None):
        if type(revision) is not int or revision<0:raise D1Error("REVISION_INVALID")
        rows=self.query("UPDATE reels_jobs SET state=?,revision=revision+1,video=coalesce(?,video),post=coalesce(?,post) WHERE page=? AND work=? AND fingerprint=? AND revision=? AND state=? RETURNING state,revision,video,post",(new,video,post,page,work,fingerprint,revision,old))
        if not rows:return None
        if len(rows)!=1 or rows[0].get("state")!=new or rows[0].get("revision")!=revision+1:raise D1Error("TRANSITION_RESULT_INVALID")
        return rows[0]
