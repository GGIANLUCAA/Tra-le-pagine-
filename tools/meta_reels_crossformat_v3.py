"""Read-only reconciliation of verified photo posts for the Reel V3 calendar.

This module classifies identities; it never grants publication authorization,
acquires a lock, alters a ledger or skips an unknown native record. An actual
release caller must hold both existing writer locks and re-read their state.
"""
import json
import re
from pathlib import Path
from tools.meta_reels_gate_v3 import PAGE,timestamp
from tools.meta_reels_worker_v3 import Hold,digest

def require(condition,reason):
    if not condition:raise Hold(reason)

def load_photo_records(root):
    root=Path(root)
    require(root.is_dir(),'PHOTO_LEDGER_MISSING')
    records=[]
    for p in sorted(root.glob('*.json')):
        require(not p.is_symlink() and p.stat().st_size<=1000000,'PHOTO_LEDGER_FILE')
        row=json.loads(p.read_text(encoding='utf-8'))
        require(isinstance(row,dict),'PHOTO_LEDGER_FORMAT')
        if p.name=='page-'+PAGE+'-lock.json':
            require(row.get('page_id')==PAGE and row.get('state') in ('held','released'),'PHOTO_LOCK_FORMAT')
            continue
        require(row.get('page_id')==PAGE and row.get('format')=='photo','PHOTO_LEDGER_SCOPE')
        require(row.get('state') in ('scheduled','published'),'PHOTO_UNRESOLVED_SESSION')
        require(isinstance(row.get('canonical_id'),str) and row['canonical_id'],'PHOTO_CANONICAL_ID')
        require(p.stem==digest({'page':PAGE,'work':row['canonical_id']}),'PHOTO_LEDGER_KEY')
        records.append(row)
    require(bool(records),'PHOTO_LEDGER_EMPTY')
    return records

def reconcile_photo_posts(reader,inventory,records,known_video_ids):
    """Return only exact photo post IDs independently confirmed by Meta.

    Preserve the entire native calendar for spacing and the separate matching
    work checks. The caller must still check every remaining native ID against
    video history. A changed inventory, receipt, attachment or time is HOLD.
    """
    require(isinstance(inventory,dict) and set(inventory)=={'published_posts','scheduled_posts','video_reels'},'INVENTORY_FORMAT')
    entries={}
    canonical=set()
    media_ids=set()
    for r in records:
        require(r.get('page_id')==PAGE and r.get('format')=='photo' and r.get('state') in ('scheduled','published'),'PHOTO_LEDGER_STATE')
        pid=r.get('post_id');media=r.get('photo_id');work=r.get('canonical_id')
        require(isinstance(pid,str) and re.fullmatch(PAGE+r'_\d+',pid) and isinstance(media,str) and re.fullmatch(r'\d+',media),'PHOTO_LEDGER_ID')
        require(isinstance(work,str) and work and work not in canonical and media not in media_ids and pid not in entries,'PHOTO_LEDGER_DUPLICATE')
        require(pid not in known_video_ids and media not in known_video_ids,'CROSSFORMAT_ID_COLLISION')
        entries[pid]=r;canonical.add(work);media_ids.add(media)
    detail={}
    for edge in ('published_posts','scheduled_posts'):
        fields='id,attachments{target,type,subattachments},'+('scheduled_publish_time' if edge=='scheduled_posts' else 'created_time')
        for p in reader.edge(edge,fields):
            pid=p.get('id')
            require(isinstance(pid,str) and pid not in detail,'DUPLICATE_NATIVE_POST')
            detail[pid]=(edge,p)
    original={str(p['id']) for edge in ('published_posts','scheduled_posts') for p in inventory[edge]}
    require(set(detail)==original,'NATIVE_CALENDAR_CHANGED')
    # Photo IDs may not also appear as a video record.
    reels={str(p['id']) for p in inventory['video_reels']}
    require(not (reels & (set(entries)|media_ids)),'PHOTO_REEL_ID_COLLISION')
    verified=set()
    for pid,r in entries.items():
        require(pid in detail,'PHOTO_MISSING')
        edge,p=detail[pid]
        data=(p.get('attachments') or {}).get('data',[])
        require(len(data)==1 and str((data[0].get('target') or {}).get('id'))==r['photo_id'],'PHOTO_ATTACHMENT_MISMATCH')
        if edge=='scheduled_posts':
            require(r['state']=='scheduled' and timestamp(p['scheduled_publish_time'])==timestamp(r['scheduled_at']),'PHOTO_TIME_MISMATCH')
            initial=next(x for x in inventory[edge] if x['id']==pid)
            require(timestamp(initial['scheduled_publish_time'])==timestamp(p['scheduled_publish_time']),'NATIVE_TIME_CHANGED')
        else:
            require(r['state'] in ('scheduled','published'),'PHOTO_STATE_MISMATCH')
        verified.add(pid)
    return verified

def remaining_unknown_ids(inventory,known_video_ids,verified_photo_ids):
    all_ids={str(p['id']) for rows in inventory.values() for p in rows}
    return all_ids-set(known_video_ids)-set(verified_photo_ids)
