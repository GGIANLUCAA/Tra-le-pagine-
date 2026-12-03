#!/usr/bin/env python3
"""Private native-pixel crop recovery from manually observed diagnostic sheets.
No edits to canonical empty indexes, no publishing, no upscale."""
import json, tempfile
from pathlib import Path
import cv2
from artvision_photo_extract_private_v1 import PRIVATE, PREFIX, meta, get, digest, get_frame, write_verified
from artvision_photo_editorial_contact_v3 import sheet

# Conservative interior boxes based on the actual six-frame diagnostic sheets.
# Coordinates normalized to native frame; these are trial crops, not approvals.
PLANS={
"3889f40d2ae9f2a401093b7ed40628609e2bd43901c64f5ac36ebc18bd949f59": [
    (28.35,(.07,.135,.93,.855),"scena d'insieme"),
    (54.81,(.07,.135,.93,.855),"filosofi centrali"),
    (107.73,(.07,.135,.93,.855),"figure in primo piano"),
    (134.19,(.07,.135,.93,.855),"gruppo narrativo laterale")],
"d11a70cbb7f55c0b59fe74d1365aec67529e1de1efb7579dcac7ab37941595fb":[
    (41.25,(.07,.26,.93,.73),"gruppo al tavolo"),
    (118.25,(.07,.26,.93,.73),"luce e gesti delle figure"),
    (156.75,(.07,.26,.93,.73),"personaggi laterali")],
"d5dfa6546f67fa65708e8b4f40e923edb2614266d667ca620cee042070bd5410":[
    (27.6,(.07,.135,.93,.855),"ritratto con mani e paesaggio")],
"54c3ce13dc6a366239fe86b18e9babf17ac978c53b6d72e24117ae3ae3db4cab":[
    (32.7,(.07,.145,.93,.445),"paesaggio superiore; escludere secondo pannello")]
}
def main():
    if meta(PRIVATE,"domains/managed").get("enabled") is not False or meta(PRIVATE,"domains/custom").get("domains")!=[]: raise RuntimeError("privacy not confirmed")
    plan=json.loads(Path("queue/artvision-photo-extraction-batch-13-20261203.json").read_text())
    with tempfile.TemporaryDirectory() as td:
        for row in plan["sources"]:
            sha=row["sha256"]
            if sha not in PLANS: continue
            doc=json.loads(get(PRIVATE,PREFIX+"details-index/video-"+sha+".json"))
            if doc["source_sha256"]!=sha or doc["items"]: raise RuntimeError("unexpected source index")
            raw=get(row["bucket"],row["key"])
            if len(raw)!=row["bytes"] or digest(raw)!=sha: raise RuntimeError("source integrity")
            p=Path(td)/"source.mp4";p.write_bytes(raw);del raw
            cap=cv2.VideoCapture(str(p))
            if not cap.isOpened(): raise RuntimeError("decode failed")
            items=[]; previews=[]
            base=PREFIX+"editorial-v3/native-crop-recovery/"+sha+"/"
            try:
                for t,box,reason in PLANS[sha]:
                    f=get_frame(cap,t)
                    if f is None:
                        items.append({"timestamp":t,"state":"HOLD_DECODE"});continue
                    h,w=f.shape[:2];x0,y0,x1,y1=[round(z*d) for z,d in zip(box,(w,h,w,h))]
                    crop=f[y0:y1,x0:x1];ch,cw=crop.shape[:2]
                    info={"timestamp_seconds":t,"crop_box_source_px":[x0,y0,x1,y1],"source_dimensions":[w,h],"output_dimensions":[cw,ch],"reason":reason,"publish_enabled":False}
                    if min(cw,ch)<540:
                        items.append(dict(info,state="HOLD_SMALL_NATIVE_CROP"));continue
                    ok,j=cv2.imencode(".jpg",crop,[cv2.IMWRITE_JPEG_QUALITY,94])
                    if not ok:
                        items.append(dict(info,state="HOLD_ENCODE"));continue
                    b=j.tobytes();key=base+"candidate-"+digest(b)+".jpg";write_verified(key,b)
                    items.append(dict(info,key=key,sha256=digest(b),state="HOLD_VISUAL_FULL_RES_RIGHTS_QA"))
                    previews.append((f"{len(items):02d} / {t:.1f}s",b))
            finally:cap.release()
            report={"source_video":row["key"],"source_sha256":sha,"items":items,"publish_enabled":False,"state":"HOLD_CROP_PILOT"}
            if previews:
                b=sheet(previews);key=base+"sheet-"+digest(b)+".jpg";write_verified(key,b);report["sheet_key"]=key
            b=json.dumps(report,ensure_ascii=False,sort_keys=True).encode();write_verified(base+"report-"+digest(b)+".json",b)
            print(json.dumps(report,ensure_ascii=False),flush=True)
if __name__=="__main__":main()
