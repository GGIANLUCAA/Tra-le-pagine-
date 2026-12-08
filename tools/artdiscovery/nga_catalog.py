"""NGA official CSV join, bounded metadata sample; no downloads of image bytes."""
import csv
import json
import re
from pathlib import Path
from urllib.parse import urlsplit

TERMS={"donne":("woman","women","girl","lady"),"bambini":("child","children","boy","girl"),
       "anziani":("old man","old woman","elderly"),"animali":("cat","dog","horse","bird"),
       "paesaggi":("landscape","river","mountain","forest"),"mistero":("night","dream","allegory")}
# Title matches are discovery hints, not visual or editorial classifications.
THEMATIC_TERMS = {
    "bambini_infanzia": [
        "child",
        "children",
        "infant",
        "baby",
        "childhood"
    ],
    "fanciulli_ragazzi": [
        "boy",
        "boys",
        "young boy",
        "youth",
        "schoolboy"
    ],
    "donne_anziane": [
        "old woman",
        "elderly woman",
        "aged woman",
        "old lady",
        "grandmother"
    ],
    "uomini_anziani": [
        "old man",
        "elderly man",
        "aged man",
        "old gentleman",
        "grandfather"
    ],
    "giovani_donne_fanciulle": [
        "young woman",
        "young lady",
        "girl",
        "maiden",
        "young women"
    ],
    "donne_piedi_scalzi": [
        "barefoot woman",
        "barefoot girl",
        "barefoot women",
        "woman with bare feet"
    ],
    "baci_amori_abbracci": [
        "kiss",
        "kissing",
        "lovers",
        "embrace",
        "embracing"
    ],
    "madri_figli": [
        "mother and child",
        "mother with child",
        "madonna and child",
        "mother and children",
        "nursing mother"
    ],
    "animali": [
        "cat",
        "cats",
        "dog",
        "dogs",
        "horse",
        "horses",
        "bird",
        "birds",
        "animal",
        "animals",
        "lion",
        "deer",
        "rabbit",
        "sheep",
        "cattle"
    ],
    "gatti_animali_misteriosi": [
        "cat",
        "cats",
        "raven",
        "owl",
        "wolf",
        "wolves",
        "ravens",
        "owls"
    ],
    "figure_mitologiche": [
        "venus",
        "apollo",
        "diana",
        "jupiter",
        "bacchus",
        "circe",
        "orpheus",
        "nymph",
        "centaur",
        "mythology",
        "psyche"
    ],
    "demoni_inferi": [
        "demon",
        "demons",
        "devil",
        "hell",
        "inferno",
        "satan"
    ],
    "angeli_celesti": [
        "angel",
        "angels",
        "archangel",
        "cherub",
        "seraph"
    ],
    "morte_aldila_trapasso": [
        "death",
        "dead",
        "afterlife",
        "skeleton",
        "vanitas",
        "memento mori",
        "underworld"
    ],
    "paura_terrore_inquietudine": [
        "fear",
        "terror",
        "horror",
        "dread",
        "fright",
        "nightmare"
    ],
    "inquietanti_enigmatici": [
        "enigma",
        "enigmatic",
        "uncanny",
        "mystery",
        "apparition",
        "phantom"
    ],
    "assurdi_strani_bizzarri": [
        "grotesque",
        "bizarre",
        "absurd",
        "capriccio",
        "fantastic vision"
    ],
    "mostri_creature_fantastiche": [
        "monster",
        "dragon",
        "griffin",
        "chimera",
        "sphinx",
        "gorgon",
        "mermaid"
    ],
    "alchimia_magia_esoterismo": [
        "alchemy",
        "alchemist",
        "magic",
        "magician",
        "occult",
        "sorcery",
        "esoteric"
    ],
    "streghe_donne_misteriose": [
        "witch",
        "witches",
        "sorceress",
        "circe",
        "medea",
        "enchantress"
    ],
    "pachamama_madre_terra": [
        "pachamama",
        "mother earth",
        "gaia",
        "terra mater"
    ],
    "terra_natura_aldila": [
        "elysium",
        "garden of eden",
        "paradise",
        "sacred grove",
        "earth and heaven"
    ],
    "foreste_incantate_natura_spirituale": [
        "enchanted forest",
        "sacred forest",
        "sacred grove",
        "mystic forest",
        "spirit of the forest"
    ],
    "solitudine_malinconia_visioni": [
        "solitude",
        "melancholy",
        "loneliness",
        "contemplation",
        "vision",
        "solitary"
    ],
    "surrealismo_sogni_incubi": [
        "dream",
        "dreams",
        "nightmare",
        "nightmares",
        "surrealism",
        "surreal",
        "dreaming"
    ]
}
_TAXONOMY = json.loads((Path(__file__).parent/"collections"/"thematic-categories.json").read_text(encoding="utf-8"))
if set(THEMATIC_TERMS)!={r["id"] for r in _TAXONOMY["categories"]}:
    raise RuntimeError("NGA title vocabulary must match canonical taxonomy")

def compile_terms(vocabulary):
    return {key:re.compile(r"\b(?:"+"|".join(re.escape(t) for t in terms)+r")\b",re.IGNORECASE)
            for key,terms in vocabulary.items()}

_TITLE_PATTERNS=compile_terms(TERMS)
_THEMATIC_PATTERNS=compile_terms(THEMATIC_TERMS)

def title_tags(title):
    return ([key for key,pattern in _TITLE_PATTERNS.items() if pattern.search(title)],
            [key for key,pattern in _THEMATIC_PATTERNS.items() if pattern.search(title)])

UUID=re.compile(r"[0-9a-fA-F-]{32,36}")

def rows(path, fields):
    with Path(path).open(encoding="utf-8-sig",newline="") as file:
        reader=csv.DictReader(file)
        if not reader.fieldnames or not fields.issubset({x.lower() for x in reader.fieldnames}):
            raise ValueError("unexpected NGA CSV schema")
        for raw in reader:
            yield {k.lower():v or "" for k,v in raw.items() if isinstance(k,str)}

def discover(objects,images,*,limit=60,artist_filter=None):
    if limit is not None and (type(limit) is not int or not 1<=limit<=300):
        raise ValueError("invalid limit")
    # Full local import is metadata only, bounded by the official CSV size.
    for path in (objects,images):
        if Path(path).stat().st_size>100_000_000:
            raise ValueError("NGA CSV exceeds local metadata budget")
    works={}
    for row in rows(objects,{"objectid","title","classification","attribution"}):
        ident=row["objectid"]
        if not ident.isdigit() or row["classification"].strip().casefold()!="painting":
            continue
        title=row["title"].strip()
        tags,thematic=title_tags(title)
        # An opt-in artist predicate admits works with non-descriptive titles.
        # Default thematic discovery remains unchanged; rights gates below still apply.
        if title and ((tags or thematic) if artist_filter is None else artist_filter(row['attribution'])):
            works[ident]=(title,row["attribution"],tags,thematic)
    selected={}
    for row in rows(images,{"depictstmsobjectid","uuid","iiifurl","openaccess","viewtype","maxpixels"}):
        ident=row["depictstmsobjectid"]
        if ident not in works or ident in selected or row["openaccess"]!="1" or row["viewtype"].casefold()!="primary" or row["maxpixels"].strip() not in ("","0"):
            continue
        u=urlsplit(row["iiifurl"])
        if not UUID.fullmatch(row["uuid"]) or u.scheme!="https" or u.netloc!="api.nga.gov" or u.query or u.fragment or u.path.rstrip("/")!="/iiif/"+row["uuid"]:
            continue
        title,artist,tags,thematic=works[ident]
        selected[ident]={"id":"nga:"+ident,"source":"NGA","title":title,"artist":artist,"tags":tags,"thematic_candidates":thematic,
            "source_url":"https://www.nga.gov/artworks/"+ident,"image_url":row["iiifurl"].rstrip("/")+"/full/!1600,1600/0/default.jpg",
            "reported_openaccess":1,"reported_maxpixels":int(row["maxpixels"]) if row["maxpixels"].strip() else None,"asset_kind":"iiif_derivative_candidate",
            "download_allowed":False,"rights_evidence":None}
        if limit is not None and len(selected)>=limit:
            break
    return {"matched_paintings":len(works),"selected":len(selected),"records":list(selected.values()),"downloads":0,"cloud_written":0}

def catalog_rows(objects, images, *, limit=None, artist_filter=None):
    """Import all eligible metadata from the local official cache by default; image acquisition remains separately bounded."""
    from nga_asset_probe import permitted
    for row in discover(objects,images,limit=limit,artist_filter=artist_filter)["records"]:
        if not permitted(row):
            continue
        yield {**row,"download_allowed":True,
               "rights_evidence":"NGA official published_images.csv openaccess=1",
               "discovery_queries":[{"genre":tag,"term":tag,"source":"nga","page":1}
                                    for tag in dict.fromkeys(row["tags"]+row["thematic_candidates"])]}

if __name__=="__main__":
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--objects",type=Path,required=True)
    parser.add_argument("--images",type=Path,required=True)
    args=parser.parse_args()
    print("NGA_METADATA",json.dumps(discover(args.objects,args.images),ensure_ascii=False))
