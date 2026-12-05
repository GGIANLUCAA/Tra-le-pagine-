"""Exact museum paintings discovered on the public web, then resolved by official API.

No search-title match can authorize a download. These are candidate themes, not
visual or editorial approvals. Existing acquisition and cooldown rules apply.
"""
from urllib.parse import urlsplit
from urllib.error import HTTPError, URLError
import time
import pilot

SEEDS=(
    ("cma","1977.37.1","Scenes of Witchcraft: Morning",("streghe_donne_misteriose","alchimia_magia_esoterismo")),
    ("cma","1977.37.2","Scenes of Witchcraft: Day",("streghe_donne_misteriose","alchimia_magia_esoterismo")),
    ("cma","1977.37.3","Scenes of Witchcraft: Evening",("streghe_donne_misteriose","alchimia_magia_esoterismo")),
    ("cma","1977.37.4","Scenes of Witchcraft: Night",("alchimia_magia_esoterismo","inquietanti_enigmatici")),
    ("met","436423","The Night-Hag Visiting Lapland Witches",("streghe_donne_misteriose","paura_terrore_inquietudine")),
    ("met","436607","An Allegory",("alchimia_magia_esoterismo","streghe_donne_misteriose","mostri_creature_fantastiche")),
)

def resolve(source, ident, title, genres):
    if source=="cma":
        obj=pilot.api("https://openaccess-api.clevelandart.org/api/artworks/"+ident,{}).get("data") or {}
        if obj.get("accession_number")!=ident or not obj.get("id") or obj.get("type")!="Painting":
            raise ValueError("not exact CMA painting")
        url=((obj.get("images") or {}).get("web") or {}).get("url")
        allowed=obj.get("share_license_status")=="CC0"
        row={"id":"cma:"+str(obj["id"]),"title":obj.get("title"),"artist":"; ".join(c.get("description","") for c in obj.get("creators") or []),
            "source":"CMA","source_url":"https://www.clevelandart.org/art/"+ident,"image_url":url,
            "download_allowed":allowed,"rights_evidence":"CMA CC0" if allowed else None,
            "museum_print_candidate":{"id":obj["id"],"title":obj.get("title"),"type":obj["type"],
                "share_license_status":obj.get("share_license_status"),"accession_number":ident,
                "images":{"print":{"url":((obj.get("images") or {}).get("print") or {}).get("url")}}}}
        host="openaccess-cdn.clevelandart.org"
    elif source=="met":
        obj=pilot.api("https://collectionapi.metmuseum.org/public/collection/v1/objects/"+ident,{})
        if str(obj.get("objectID"))!=ident or obj.get("classification")!="Paintings":
            raise ValueError("not exact Met painting")
        url=obj.get("primaryImageSmall") or obj.get("primaryImage")
        allowed=obj.get("isPublicDomain") is True
        row={"id":"met:"+ident,"title":obj.get("title"),"artist":obj.get("artistDisplayName"),
             "source":"MET","source_url":"https://www.metmuseum.org/art/collection/search/"+ident,
             "image_url":url,"original_url":obj.get("primaryImage"),
             "download_allowed":allowed,"rights_evidence":"MET Open Access isPublicDomain=true" if allowed else None}
        host="images.metmuseum.org"
    else:
        raise ValueError("unsupported seed source")
    if title.casefold()!=str(row.get("title") or "").strip().casefold():
        raise ValueError("exact title mismatch")
    u=urlsplit(url or "")
    if u.scheme!="https" or u.netloc!=host or u.query or u.fragment:
        raise ValueError("unexpected image URL")
    row.update(web_seed=True,reported_medium="Painting",
               discovery_queries=[{"genre":g,"term":title,"method":"verified_museum_web_seed"} for g in genres],
               analysis_status="NOT_RUN",publication_status="HOLD")
    return row

def collect(catalog, genres, sources, blocked, errors, *, delay=time.sleep):
    active=set(genres)
    known={q.get("term") for row in catalog.all() if row.get("web_seed") for q in row.get("discovery_queries",[])}
    for source,ident,title,tags in SEEDS:
        if source not in sources or source in blocked or not active.intersection(tags) or title in known:
            continue
        try:
            catalog.ingest([resolve(source,ident,title,tags)])
        except (ValueError,TypeError,KeyError,OSError) as exc:
            errors.append({"source":source,"stage":"exact_web_seed","identifier":ident,"error":type(exc).__name__,"http":getattr(exc,"code",None)})
            if isinstance(exc,HTTPError) and exc.code in (403,429):
                blocked.add(source)
            elif isinstance(exc,(URLError,TimeoutError)):
                blocked.add(source)
        finally:
            delay(1)
