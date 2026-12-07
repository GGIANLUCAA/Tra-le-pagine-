"""Read-only native reconciliation. No writes or automatic publication.
An accepted native ID must be confirmed by attachment identity, not title.
"""
from tools.photo_social_release_v1 import native_post_id,numeric_id,require,timestamp
from tools.photo_social_daily_planner import PAGE_ID,BLOCKING

def reconcile(entries,published,scheduled):
    require(isinstance(published,list) and isinstance(scheduled,list),"INVENTORY_FORMAT")
    allposts={}
    for state,rows in (("published",published),("scheduled",scheduled)):
        for p in rows:
            ident=p.get("id")
            require(native_post_id(ident) and ident not in allposts,"NATIVE_ID_CONFLICT")
            allposts[ident]=(state,p)
    results=[];mapped=set();known=set()
    for r in entries:
        require(r.get("page_id")==PAGE_ID and r.get("format")=="photo" and r.get("state") in BLOCKING,"LEDGER_ENTRY")
        ident=r.get("post_id");photo=r.get("photo_id")
        result={"canonical_id":r["canonical_id"],"stored_state":r["state"],"post_id":ident,"status":"HOLD_UNCONFIRMED"}
        if native_post_id(ident) and numeric_id(photo) and ident in allposts:
            require(ident not in mapped,"DUPLICATE_LEDGER_POST")
            mapped.add(ident)
            state,p=allposts[ident]
            media=(p.get("attachments") or {}).get("data",[])
            actual=len(media)==1 and str((media[0].get("target") or {}).get("id"))==photo
            when=state=="published" or str(p.get("scheduled_publish_time"))==str(timestamp(r["scheduled_at"]))
            if actual and when:
                result["status"]=state.upper()+"_IDENTITY_CONFIRMED"
                known.add(ident)
            else:result["status"]="HOLD_NATIVE_MISMATCH"
        results.append(result)
    return {"results":results,"confirmed_photo_post_ids":sorted(known),"unresolved":sum(x["status"].startswith("HOLD") for x in results),"publish":False}
