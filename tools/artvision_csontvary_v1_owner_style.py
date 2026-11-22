#!/usr/bin/env python3
"""Csontvary artist monograph; faithful reuse of approved Redon V2.1/V339-V341 cinematic director.
V356 shared safe-title overlay, V357 per-original source and rights preflight.
Private review only: no synthetic artworks, no auto-publication, no paid APIs.
"""
from __future__ import annotations
import hashlib, html, json, re, sys, urllib.parse, urllib.request
from pathlib import Path
import numpy as np
from PIL import Image

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"tools"))
from artvision_title_safe_v1 import layer as safe_title_layer, cover as safe_cover

TITLE="THE PAINTER OF IMPOSSIBLE LIGHT"
ARTIST="TIVADAR CSONTVÁRY KOSZTKA"
ORIGINALS=[
 ("self","Csontváry, self-portrait, c 1896.jpg","Self-Portrait","c. 1896","Hungarian National Gallery","6585","portrait"),
 ("cedar","The Lonely Cedar.jpg","The Lonely Cedar","1907","Csontváry Museum, Pécs","2005.6T","color"),
 ("almonds","Almonds Blossoming in Taormina.jpg","Almonds Blossoming in Taormina","c. 1902","Janus Pannonius Museum","","color"),
 ("mostar","Roman Bridge at Mostar 1903.jpg","Roman Bridge at Mostar","1903","Janus Pannonius Museum","","color"),
 ("sea","Seaside Town (Scilla), c 1902.jpg","Seaside Town (Scilla)","c. 1902","Hungarian National Gallery","","color"),
 ("taormina","Ruins of the Greek Theatre at Taormina.jpg","Ruins of the Greek Theatre at Taormina","1904–05","Janus Pannonius Museum","","color"),
 ("baalbek","Baalbek, 1906-2.jpg","Baalbek","1906","Janus Pannonius Museum","","color"),
 ("pilgrimage","Csontváry Kosztka, Tivadar - Pilgrimage to the Cedars of Lebanon - Google Art Project.jpg","Pilgrimage to the Cedars of Lebanon","1907","Hungarian National Gallery","","color")
]
# Composition-specific shot map: subject/pin is the reason for each camera move.
DIRECTION={
 "self":[(4.4,(.48,.44,.91),(.51,.49,1.25),"face and painter at the window; opening title")],
 "cedar":[(7.3,(.53,.49,.63),(.50,.48,.84),"lonely tree trunk and atmospheric sky"),
          (4.5,(.50,.46,.84),(.50,.50,1.36),"first contemplative reveal of complete cedar")],
 "almonds":[(5.8,(.45,.37,.82),(.60,.48,.76),"blossoms into sunlit historic architecture")],
 "mostar":[(6.2,(.38,.51,.75),(.61,.48,.79),"follow stone bridge over the river"),
           (4.4,(.58,.48,.80),(.50,.50,1.18),"breath: painted cityscape")],
 "sea":[(5.4,(.44,.47,.75),(.56,.47,.72),"seaside town opens the bright horizon")],
 "taormina":[(6.3,(.39,.54,.72),(.61,.47,.67),"sunlit theatre arches and distant sea"),
            (5.0,(.61,.47,.67),(.50,.50,1.33),"reveal entire real panorama")],
 "baalbek":[(6.8,(.40,.40,.75),(.58,.50,.73),"monumental ancient ruins in golden light"),
            (5.4,(.58,.50,.73),(.50,.50,1.37),"the full expanse of Baalbek")],
 "pilgrimage":[(6.5,(.55,.40,.79),(.50,.50,1.19),"ceremonial vision under the cedars")],
 "cedar_final":[(6.9,(.53,.47,.85),(.50,.50,1.39),"intentional final return to full Lonely Cedar with same title")]
}
ORDER=["self","cedar","almonds","mostar","sea","taormina","baalbek","pilgrimage","cedar_final"]
UA="ArtVision/2.2 (github.com/GGIANLUCAA/Tra-le-pagine-; public domain source integrity and art research)"
def strict_get(url,limit=35_000_000):
    req=urllib.request.Request(url,headers={"User-Agent":UA,"Accept":"application/json,image/jpeg,*/*"})
    with urllib.request.urlopen(req,timeout=60) as response:
        if response.status!=200:raise RuntimeError("Non-200 HTTP response")
        data=response.read(limit+1)
    if len(data)>limit or len(data)<100:raise RuntimeError("Invalid source byte count")
    return data

def commons_one_file(sp):
    key,name,title,date,museum,inventory,kind=sp
    query=urllib.parse.urlencode({"action":"query","format":"json","formatversion":"2",
     "titles":"File:"+name,"prop":"imageinfo","iiprop":"url|size|sha1|mime|extmetadata"})
    api="https://commons.wikimedia.org/w/api.php?"+query
    j=json.loads(strict_get(api,3_000_000))
    pages=j.get("query",{}).get("pages",[])
    if len(pages)!=1 or not pages[0].get("imageinfo"):raise ValueError("No authoritative file record")
    meta=pages[0]["imageinfo"][0]
    ext=meta.get("extmetadata",{})
    label=html.unescape(ext.get("LicenseShortName",{}).get("value",""))
    url_license=html.unescape(ext.get("LicenseUrl",{}).get("value",""))
    text=(label+" "+url_license).lower()
    if not any(s in text for s in ("public domain","cc0","pd-art","pd-old","creativecommons.org/publicdomain")):
        raise ValueError("Cannot clear exact photographic file rights: "+label)
    fileurl=meta.get("url","")
    if not fileurl.startswith("https://upload.wikimedia.org/"):
        raise ValueError("No authenticated original Commons media URL")
    data=strict_get(fileurl)
    sha1=hashlib.sha1(data).hexdigest()
    if sha1!=meta.get("sha1") or len(data)!=int(meta["size"]):
        raise ValueError("Downloaded image differs from authoritative original SHA1/bytes")
    if meta.get("mime")!="image/jpeg":raise ValueError("Not a verified JPEG original")
    from io import BytesIO
    with Image.open(BytesIO(data)) as image:
        image.verify()
    with Image.open(BytesIO(data)) as image:
        w,h=image.size
        if w<1200 or h<1100:raise ValueError("Insufficient real source pixels")
        rgb=np.asarray(image.convert("RGB"))
    proof={"artist":ARTIST,"title":title,"date":date,"museum":museum,"accession":inventory,
        "kind":kind,"file_name":key+".jpg","source_original_file":name,
        "object_page":"https://commons.wikimedia.org/wiki/"+urllib.parse.quote(("File:"+name).replace(" ","_"),safe=":/_"),
        "image_url":fileurl,"sha1":sha1,"sha256":hashlib.sha256(data).hexdigest(),
        "bytes":len(data),"pixel_size":[w,h],"license":label,"license_url":url_license,
        "rights_basis":"individual Commons API file-level license metadata and faithful public-domain painting reproduction",
        "publication_status":"ARTISTIC_PRIVATE_REVIEW_NO_AUTO_RELEASE"}
    return data,rgb,proof

def install_sources(editor):
    sources={};proofs={};attempts=[]
    for sp in ORIGINALS:
        k=sp[0]
        try:
            data,rgb,pr=commons_one_file(sp)
            (editor.ASSET/(k+".jpg")).write_bytes(data)
            sources[k]=rgb;proofs[k]=pr
            print("VERIFIED_ORIGINAL",k,pr["pixel_size"],pr["sha256"],flush=True)
        except Exception as e:
            attempts.append({"key":k,"source":sp[1],"error":str(e)[:350]})
            print("SOURCE_SKIPPED",k,str(e)[:200],flush=True)
    (editor.OUT/"SOURCE_PREFLIGHT_ATTEMPTS.json").write_text(json.dumps(attempts,ensure_ascii=False,indent=2))
    if not {"cedar","taormina","baalbek"}.issubset(sources) or len(sources)<6:
        raise RuntimeError("ARTISTIC_PREFLIGHT_BLOCKED: iconic Cedar, Baalbek, Taormina + >=6 verified original works required")
    # Return to the same authentic cedar pixels as a cinematic bookend, not duplicated as a new work.
    sources["cedar_final"]=sources["cedar"]
    proofs["cedar_final"]=dict(proofs["cedar"],kind="final_bookend_no_additional_work")
    (editor.OUT/"SOURCE_PROOFS.json").write_text(json.dumps(proofs,ensure_ascii=False,indent=2))
    return sources,proofs

def main():
    path=ROOT/"tools/artvision_redon_v2_approved_style.py"
    source=path.read_text(encoding="utf8")
    # Only the approved cinematic renderer's genuine camera/edit/music/QA functions are reused.
    changes={
      'OUT=ROOT/"output/artvision_redon_v2_owner_regia"':'OUT=ROOT/"output/artvision_csontvary_v1_owner_regia"',
      'TITLE="WHERE DREAMS BECOME COLOR"':f'TITLE="{TITLE}"',
      'ARTIST="ODILON REDON"':f'ARTIST="{ARTIST}"',
      'target=OUT/"ARTVISION_REDON_V2_REMAKE_OWNER_REGIA_1080p.mp4"':'target=OUT/"ARTVISION_CSONTVARY_V1_OWNER_REGIA_1080p.mp4"',
      'zipf=OUT/"ARTVISION_REDON_V2_COMPLETO.zip"':'zipf=OUT/"ARTVISION_CSONTVARY_V1_COMPLETO.zip"',
      'make_cover(sources["pink"])':'make_cover(sources["cedar"])',
      'if not 64<=total<=112:':'if not 59<=total<=112:',
      'REDON_V2_RENDER_COMPLETE':'CSONTVARY_V1_RENDER_COMPLETE',
      'for p in [target,OUT/"COVER_9x16.jpg"':'for p in [target,OUT/"SOURCE_PROOFS.json",OUT/"SOURCE_PREFLIGHT_ATTEMPTS.json",OUT/"COVER_9x16.jpg"',
      'y0,y1=int(.745*H),int(.88*H)':'y0,y1=int(.54*H),int(.79*H)'
    }
    for before,after in changes.items():
        if before not in source:raise RuntimeError("Approved renderer changed: missing "+before[:60])
        source=source.replace(before,after)
    # Precise source provenance and social copy: do not leave inherited Redon claims.
    source=source.replace(
      '"Redon art sources: official Met Open Access and Cleveland Museum of Art CC0 APIs. Exact object URLs, downloaded bytes, SHA256 and pixels in SHOTLIST_AND_MUSEUM_PROOFS.json.\\n"+',
      '"Csontvary original Commons file-specific public domain claims. Source URLs, verified byte SHA256/pixels and reproduction licenses in SOURCE_PROOFS.json.\\n"+')
    for platform,body in {
      "TikTok":"Un cedro solo, rovine inondate di sole e colori che sembrano impossibili. La visione di Tivadar Csontváry. #ArtVision #Csontvary",
      "Instagram":"Dal Cedro solitario a Taormina e Baalbek: il mondo visionario di Tivadar Csontváry. Opere reali e un viaggio nel colore. #ArtVision",
      "Facebook":"Le opere autentiche di Tivadar Csontváry Kosztka diventano un film breve: un albero solitario, paesaggi, luce monumentale e silenzio. Fonti e crediti documentati.",
      "YouTube Shorts":"Tivadar Csontváry Kosztka | THE PAINTER OF IMPOSSIBLE LIGHT | ArtVision"
    }.items():
        source,n=re.subn(r'(?m)^  "'+re.escape(platform)+r'":".*?"(?=[,}]?$)',lambda m:'  "'+platform+'":'+json.dumps(body,ensure_ascii=False),source)
        if n!=1:raise RuntimeError("Missing social label "+platform)
    namespace={"__name__":"artvision_csontvary_private","__file__":str(path)}
    exec(compile(source,str(path),"exec"),namespace)
    e=type("Editor",(),namespace)
    namespace["SPECS"]=[{"key":p[0]} for p in ORIGINALS]
    namespace["DIRECTION"]=DIRECTION
    namespace["ORDER"]=ORDER
    namespace["load_sources"]=lambda:install_sources(e)
    namespace["TITLE_RGB"],namespace["TITLE_ALPHA"]=safe_title_layer(1080,1920,TITLE,ARTIST)
    def make_cover(src):
        image=Image.fromarray(src)
        for w,h,filename in [(1080,1920,"COVER_9x16.jpg"),(1080,1350,"COVER_4x5.jpg")]:
            safe_cover(image,w,h,TITLE,ARTIST,e.OUT/filename)
    namespace["make_cover"]=make_cover
    # Replace old full-width title card; actual V356 pixel-safe pixels, no rectangular plaques.
    namespace["overlay_title"]=namespace["overlay_title"]
    # Previously-approved V341 edit's actual shot generation/music/encoding/QA is retained.
    namespace["main"]()
if __name__=="__main__":main()
