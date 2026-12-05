"""ArtDiscovery V2: bounded discovery, persistent catalog, optional private previews."""
import argparse
import hashlib
import io
import json
import math
import re
import sqlite3
import time
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from collections import defaultdict, deque

import editorial
import pilot
from expansion_candidates import wellcome, princeton, internet_archive, smk
from international_candidates import japan_search

def met(term, page, limit, *, paintings_only=False):
    root="https://collectionapi.metmuseum.org/public/collection"
    data=pilot.api(root+"/v1.1/search", {"q":term,"hasImages":"true",
                   "medium":"Paintings","offset":(page-1)*limit,"limit":limit})
    for key in (data.get("objectIDs") or [])[:limit]:
        time.sleep(0.2)
        try:
            x=json.loads(pilot.fetch(root+"/v1/objects/"+str(int(key)), 5_000_000))
        except HTTPError as e:
            # Let the caller isolate the entire source on access denial/throttling.
            if e.code in (403,429):
                raise
            print("MET_OBJECT_ERROR",key,type(e).__name__,e.code)
            continue
        except (OSError,ValueError,TypeError) as e:
            # Individual malformed or unavailable objects do not drop the page.
            print("MET_OBJECT_ERROR",key,type(e).__name__)
            continue
        if paintings_only and str(x.get("classification") or "").casefold()!="paintings": continue
        url=x.get("primaryImageSmall") or x.get("primaryImage")
        allowed=x.get("isPublicDomain") is True
        yield {"id":"met:"+str(key),"title":x.get("title"),"artist":x.get("artistDisplayName"),
               "date":x.get("objectDate"),"source":"MET","source_url":x.get("objectURL"),"reported_medium":x.get("classification"),
               "image_url":url,"download_allowed":allowed and bool(url),
               "rights_evidence":"MET Open Access isPublicDomain=true" if allowed else None,
               "original_url":x.get("primaryImage")}

def commons(term,page,limit):
    """Public Commons file search. Keep non-PD/CC0 results as references."""
    doc=pilot.api("https://commons.wikimedia.org/w/api.php",{
        "action":"query","format":"json","formatversion":2,
        "generator":"search","gsrsearch":term+" painting filetype:bitmap",
        "gsrnamespace":6,"gsrlimit":min(limit,10),"gsroffset":(page-1)*min(limit,10),
        "prop":"imageinfo","iiprop":"url|mime|extmetadata","iiurlwidth":960,
        "iiextmetadatafilter":"Artist|DateTimeOriginal|LicenseShortName|LicenseUrl|Copyrighted|Restrictions",
        "maxlag":5})
    yield from commons_rows(doc)


ELDERLY_WOMEN_CATEGORY = "Category:Portrait paintings of old women"
ELDERLY_WOMEN_GENRE = "donne_anziane"
COMMONS_PAINTING_COLLECTIONS = {
    ELDERLY_WOMEN_GENRE: ELDERLY_WOMEN_CATEGORY,
    "donne_piedi_scalzi": "Category:Paintings of barefoot women",
    "uomini_anziani": "Category:Portrait paintings of old men",
    "morte_aldila_trapasso": "Category:Death in paintings",
    "fanciulli_ragazzi": "Category:Portrait paintings of boys",
    "baci_amori_abbracci": "Category:Kisses in paintings",
    "demoni_inferi": "Category:Paintings of demons",
    "streghe_donne_misteriose": "Category:Witches in paintings",
    "foreste_incantate_natura_spirituale": "Category:Paintings of fairies",
}


def collect_elderly_women_page(catalog):
    """Compatibility entry point for the original collection."""
    return collect_commons_collection_page(catalog, ELDERLY_WOMEN_GENRE)


def collect_commons_collection_page(catalog, genre):
    """One direct file page per collection, with independent persistent cursors."""
    from urllib.parse import quote
    key = COMMONS_PAINTING_COLLECTIONS[genre]
    catalog.db.execute("CREATE TABLE IF NOT EXISTS collection_cursors(name TEXT PRIMARY KEY, token TEXT, done INTEGER NOT NULL)")
    state = catalog.db.execute("SELECT token,done FROM collection_cursors WHERE name=?", (key,)).fetchone()
    if state and state[1]:
        return
    params = {
        "action": "query", "format": "json", "formatversion": 2,
        "generator": "categorymembers", "gcmtitle": key, "gcmnamespace": 6,
        "gcmtype": "file", "gcmlimit": 10, "prop": "imageinfo",
        "iiprop": "url|mime|extmetadata", "iiurlwidth": 960,
        "iiextmetadatafilter": "Artist|DateTimeOriginal|LicenseShortName|LicenseUrl|Copyrighted|Restrictions",
        "maxlag": 5,
    }
    if state and state[0]:
        params.update(json.loads(state[0]))
    doc = pilot.api("https://commons.wikimedia.org/w/api.php", params)
    if doc.get("error"):
        raise ValueError("Commons category API: " + str(doc["error"].get("code", "unknown")))
    pages = doc.get("query", {}).get("pages", [])
    if not isinstance(pages, list) or not pages:
        raise ValueError("Commons category returned no file pages")
    cursor = doc.get("continue")
    if cursor is not None:
        if (not isinstance(cursor, dict) or set(cursor) != {"continue", "gcmcontinue"}
                or any(not isinstance(v, str) or not v or len(v) > 4000 for v in cursor.values())
                or (state and state[0] and cursor == json.loads(state[0]))):
            raise ValueError("invalid or repeated Commons category continuation")
    rows = {r["id"]: r for r in commons_rows(doc)}
    for page in pages:
        title, pageid = page.get("title"), page.get("pageid")
        if not isinstance(title, str) or not title.startswith("File:") or type(pageid) is not int:
            raise ValueError("unexpected non-file Commons category member")
        rid = "commons:" + str(pageid)
        row = rows.get(rid)
        if row is None:
            row = {"id": rid, "title": title.removeprefix("File:"), "source": "COMMONS",
                   "source_url": "https://commons.wikimedia.org/wiki/" + quote(title.replace(" ", "_")),
                   "image_url": None, "download_allowed": False, "rights_evidence": None}
        row.update(discovery_queries=[{"genre": genre, "term": key}],
                   analysis_status="NOT_RUN", publication_status="HOLD")
        catalog.ingest([row])
    catalog.db.execute("INSERT INTO collection_cursors VALUES(?,?,?) ON CONFLICT(name) DO UPDATE SET token=excluded.token,done=excluded.done",
                       (key, json.dumps(cursor) if cursor else None, int(cursor is None)))
    catalog.db.commit()


def commons_exact(titles):
    """Resolve specific Commons filenames using the same rights parser as search."""
    if not isinstance(titles,(list,tuple)) or not 1<=len(titles)<=5:
        raise ValueError("Commons exact batch limit")
    if any(not isinstance(t,str) or not 1<=len(t)<=240 or any(c in t for c in '|<>\\/\r\n') for t in titles):
        raise ValueError("invalid Commons filename")
    requested={t.replace('_',' ') for t in titles}
    doc=pilot.api("https://commons.wikimedia.org/w/api.php",{
        "action":"query","format":"json","formatversion":2,
        "titles":"|".join("File:"+t for t in titles),
        "prop":"imageinfo","iiprop":"url|mime|extmetadata","iiurlwidth":960,
        "iiextmetadatafilter":"Artist|DateTimeOriginal|LicenseShortName|LicenseUrl|Copyrighted|Restrictions",
        "maxlag":5})
    for row in commons_rows(doc):
        if row['title'].replace('_',' ') in requested:
            yield row


def commons_rows(doc):
    from urllib.parse import urlsplit
    from html import unescape
    import re
    if doc.get("error"):
        raise ValueError("Commons API: "+str(doc["error"].get("code","unknown")))
    for x in sorted(doc.get("query",{}).get("pages",[]),key=lambda p:p.get("index",0)):
        ii=(x.get("imageinfo") or [{}])[0]
        if ii.get("mime") not in ("image/jpeg","image/png","image/webp"): continue
        def value(k):
            return str((ii.get("extmetadata",{}).get(k) or {}).get("value",""))
        url=ii.get("thumburl") or ii.get("url")
        if not url: continue
        parsed=urlsplit(url)
        license_name=value("LicenseShortName").strip()
        license_url=value("LicenseUrl").strip()
        # Only known Wikimedia image hosts and conservative reuse evidence.
        allowed=(parsed.scheme=="https" and parsed.hostname=="upload.wikimedia.org"
            and not parsed.username and not parsed.password
            and not value("Restrictions").strip()
            and ((license_name in ("Public domain","PD","PDM") and value("Copyrighted").lower()=="false")
            or (license_name=="CC0" and license_url.startswith("https://creativecommons.org/publicdomain/zero/1.0/"))))
        yield {"id":"commons:"+str(x["pageid"]),"title":x.get("title","").removeprefix("File:"),
               "artist":unescape(re.sub("<[^>]+>"," ",value("Artist"))).strip(),
               "date":value("DateTimeOriginal"),"source":"COMMONS",
               "source_url":ii.get("descriptionurl"),"image_url":url,
               "download_allowed":allowed,"rights_evidence":("Commons "+license_name) if allowed else None,
               "reported_license":license_name,"reported_license_url":license_url,
               "reported_copyrighted":value("Copyrighted"),"reported_restrictions":value("Restrictions")}

def openverse(term,page,limit):
    """Broad cross-institution discovery, reference-only until source validation."""
    doc=pilot.api("https://api.openverse.org/v1/images/",{
        "q":term+" painting","page":page,"page_size":min(limit,20),"mature":"false"})
    if "results" not in doc: raise ValueError("Openverse search response missing results")
    for x in doc["results"]:
        if not x.get("id") or not x.get("foreign_landing_url"): continue
        yield {"id":"openverse:"+str(x["id"]),"title":x.get("title"),"artist":x.get("creator"),
               "date":None,"source":"OPENVERSE","source_url":x["foreign_landing_url"],
               "image_url":x.get("url"),"download_allowed":False,"rights_evidence":None,
               "reported_license":x.get("license"),"reported_license_url":x.get("license_url"),
               "upstream_provider":x.get("provider"),"upstream_source":x.get("source")}

def library_of_congress(term, page, limit):
    doc = pilot.api("https://www.loc.gov/photos/", {
        "q": term, "fo": "json", "sp": page, "c": limit,
    })
    for item in doc.get("results", []):
        url = item.get("id")
        if not url or not item.get("title"):
            continue
        yield {
            "id": f"loc:{url}", "source": "Library of Congress", "source_url": url,
            "title": item["title"], "date": item.get("date"),
            "download_allowed": False, "rights_evidence": None,
        }

def victoria_and_albert(term, page, limit):
    doc = pilot.api("https://api.vam.ac.uk/v2/objects/search", {
        "q": term, "page": page, "page_size": limit,
    })
    for item in doc["records"]:
        key = item.get("systemNumber")
        title = item.get("_primaryTitle") or item.get("objectType")
        if not key or not title:
            continue
        yield {
            "id": f"vam:{key}", "source": "V&A", "title": title,
            "source_url": f"https://collections.vam.ac.uk/item/{key}/",
            "artist": (item.get("_primaryMaker") or {}).get("name"),
            "date": item.get("_primaryDate"),
            "object_type": item.get("objectType"),
            "download_allowed": False, "rights_evidence": None,
        }


def rijksmuseum(term, page, limit):
    """Official Linked Art search; reference-only until asset rights verified.
    The API uses 100-item token pages, not numeric offsets. Bound the walk
    and slice virtual pages without trusting arbitrary next URLs.
    """
    from urllib.parse import parse_qs
    root = "https://data.rijksmuseum.nl/search/collection"
    params = {"title": term, "type": "painting", "imageAvailable": "true"}
    offset = (page - 1) * limit
    remaining = limit
    for _ in range(21):
        doc = pilot.api(root, params)
        items = doc["orderedItems"]
        if not isinstance(items, list):
            raise ValueError("Rijksmuseum invalid search response")
        if offset < len(items):
            selected = items[offset:offset + remaining]
            for item in selected:
                uri = item.get("id", "")
                if not re.fullmatch(r"https://id\.rijksmuseum\.nl/[0-9]+", uri):
                    continue
                key = uri.rsplit("/", 1)[-1]
                # Resolve descriptive metadata using the official resolver.
                try:
                    detail = json.loads(pilot.fetch("https://data.rijksmuseum.nl/" + key + "?_profile=la-framed", 2_000_000))
                    title = detail.get("_label")
                    if not title:
                        title = next((n.get("content") for n in detail.get("identified_by", [])
                                      if n.get("type") == "Name" and n.get("content")), None)
                except (ValueError, KeyError, OSError):
                    title = None
                yield {"id": "rijks:" + key, "source": "Rijksmuseum",
                       "title": title or "Rijksmuseum object " + key,
                       "source_url": uri, "download_allowed": False,
                       "rights_evidence": None}
                time.sleep(0.2)
            remaining -= len(selected)
            if remaining <= 0:
                return
            offset = 0
        else:
            offset -= len(items)
        next_url = doc.get("next", {}).get("id")
        if not next_url:
            return
        u = urlsplit(next_url)
        query = parse_qs(u.query)
        token = query.get("pageToken", [])
        if (u.scheme != "https" or u.netloc != "data.rijksmuseum.nl"
                or u.path != "/search/collection" or len(token) != 1
                or not token[0] or token[0] == params.get("pageToken")):
            raise ValueError("Rijksmuseum unsafe or repeated page token")
        params = {**params, "pageToken": token[0]}
        time.sleep(1)
    raise ValueError("Rijksmuseum page walk exceeds bounded budget")


SOURCES={"aic":pilot.chicago,"cma":pilot.cleveland,"met":met,"commons":commons,"openverse":openverse,"loc":library_of_congress,"vam":victoria_and_albert,"rijks":rijksmuseum,"wellcome":wellcome,"princeton":princeton,"internet_archive":internet_archive,"smk":smk,"japan_search":japan_search}
WEIGHTS="https://raw.githubusercontent.com/LAION-AI/aesthetic-predictor/main/sa_0_4_vit_b_32_linear.pth"

class AestheticVision(pilot.Vision):
    def __init__(self):
        super().__init__()
        self.groups["proxies"] = {**self.groups["proxies"], **editorial.VISUAL}
        self.pairs = [pair for group in self.groups.values() for pair in group.values()]
        torch=self.torch
        self.head=torch.nn.Linear(512,1)
        raw=pilot.fetch(WEIGHTS,1_000_000)
        self.weights_sha256=hashlib.sha256(raw).hexdigest()
        self.head.load_state_dict(torch.load(io.BytesIO(raw),map_location="cpu",weights_only=True))
        self.head.eval()
        prompts = [prompt for pair in self.pairs for prompt in pair]
        inputs = self.processor(text=prompts, return_tensors="pt", padding=True)
        with torch.no_grad():
            encoded = self.model.text_projection(self.model.text_model(**inputs).pooler_output)
            self.text_vectors = torch.nn.functional.normalize(encoded, dim=-1)

    def analyze(self,img):
        t=self.torch
        pixels=self.processor(images=img,return_tensors="pt")["pixel_values"]
        with t.no_grad():
            embedding=self.model.visual_projection(self.model.vision_model(pixel_values=pixels).pooler_output)
            embedding=t.nn.functional.normalize(embedding,dim=-1)
            score=float(self.head(embedding).item())
            logits = (embedding @ self.text_vectors.T * self.model.logit_scale.exp()).reshape(-1, 2)
            margins = (logits[:, 0] - logits[:, 1]).tolist()
        result = self.interpret_margins(margins)
        if not math.isfinite(score):
            raise ValueError("nonfinite aesthetic score")
        result.update(aesthetic_raw=round(score,4),aesthetic_model="LAION linear V1 / CLIP B32",
                      aesthetic_weights_sha256=self.weights_sha256,
                      aesthetic_status="UNCALIBRATED_ART_DOMAIN",
                      analysis_status="VISUAL_V2_UNCALIBRATED")
        return result

class Catalog:
    def __init__(self, path):
        path.parent.mkdir(parents=True,exist_ok=True)
        self.db=sqlite3.connect(path)
        self.db.execute("CREATE TABLE IF NOT EXISTS works(id TEXT PRIMARY KEY, payload TEXT NOT NULL)")
        self.db.execute("CREATE TABLE IF NOT EXISTS cursors(source TEXT, genre TEXT, term TEXT, page INTEGER NOT NULL, PRIMARY KEY(source,genre,term))")
        self.db.commit()
    def next_page(self, source, genre, term):
        row=self.db.execute("SELECT page FROM cursors WHERE source=? AND genre=? AND term=?", (source,genre,term)).fetchone()
        return row[0] if row else 1
    def advance(self,source,genre,term,page):
        self.db.execute("INSERT INTO cursors VALUES(?,?,?,?) ON CONFLICT(source,genre,term) DO UPDATE SET page=excluded.page", (source,genre,term,page))
        self.db.commit()
    def get(self,key):
        row=self.db.execute("SELECT payload FROM works WHERE id=?",(key,)).fetchone()
        return json.loads(row[0]) if row else None
    def put(self,row):
        self.db.execute("INSERT INTO works VALUES(?,?) ON CONFLICT(id) DO UPDATE SET payload=excluded.payload",
                        (row["id"],json.dumps(row,ensure_ascii=False,allow_nan=False)))
        self.db.commit()
    def all(self):
        return [json.loads(r[0]) for r in self.db.execute("SELECT payload FROM works ORDER BY id")]
    def ingest(self,rows):
        for row in rows:
            old=self.get(row["id"])
            if old:
                queries={json.dumps(q,sort_keys=True):q for q in old.get("discovery_queries",[])+row["discovery_queries"]}
                # Preserve analysis only while the same source image and permission remain.
                if all(old.get(key) == row.get(key) for key in
                       ("image_url", "download_allowed", "rights_evidence")):
                    row = {**old, **{k: v for k, v in row.items()
                                    if k not in {"analysis_status", "publication_status"}}}
                row["discovery_queries"]=list(queries.values())
            self.put(row)
    def close(self):
        self.db.close()

# Explicit owner-approved seeds: resolve exact museum IDs, never a fuzzy title match.
PRIORITY_WORKS = (
    ("aic", "76395", "Flower Clouds"),
    ("cma", "1926.1976", "Violette Heymann"),
    ("cma", "1946.8", "The Wren and the Bear"),
    ("cma", "1965.233", "Twilight in the Wilderness"),
    ("cma", "1915.684", "The Monastery of San Pedro"),
    ("cma", "1994.197", "The Garden Court"),
    ("cma", "2024.32", "The Good Samaritan"),
    ("cma", "1926.25", "Orpheus"),
)

def priority_museum_work(source, identifier, title):
    if source == "aic":
        x = pilot.api("https://api.artic.edu/api/v1/artworks/" + identifier,
                      {"fields": pilot.FIELDS}).get("data") or {}
        if str(x.get("id")) != identifier or not x.get("image_id"):
            raise ValueError("AIC exact record unavailable")
        row = {"id": "aic:" + identifier, "title": x.get("title"),
               "artist": x.get("artist_display"), "date": x.get("date_display"),
               "source": "AIC", "source_url": "https://www.artic.edu/artworks/" + identifier,
               "image_url": "https://www.artic.edu/iiif/2/" + x["image_id"] + "/full/843,/0/default.jpg",
               "download_allowed": x.get("is_public_domain") is True,
               "rights_evidence": "AIC is_public_domain=true" if x.get("is_public_domain") is True else None}
    elif source == "cma":
        x = pilot.api("https://openaccess-api.clevelandart.org/api/artworks/" + identifier, {}).get("data") or {}
        if not isinstance(x, dict) or x.get("accession_number") != identifier or not x.get("id"):
            raise ValueError("CMA exact record unavailable")
        image = ((x.get("images") or {}).get("web") or {}).get("url")
        if not image:
            raise ValueError("CMA image unavailable")
        allowed = x.get("share_license_status") == "CC0"
        row = {"id": "cma:" + str(x["id"]), "title": x.get("title"),
               "artist": "; ".join(c.get("description", "") for c in x.get("creators") or []),
               "date": x.get("creation_date"), "source": "CMA",
               "source_url": "https://www.clevelandart.org/art/" + identifier,
               "image_url": image, "download_allowed": allowed,
               "rights_evidence": "CMA CC0" if allowed else None}
    else:
        raise ValueError("unsupported exact museum")
    if title.casefold() not in str(row.get("title") or "").casefold():
        raise ValueError("exact record title mismatch")
    u = urlsplit(row["image_url"])
    if u.scheme != "https" or u.hostname not in {"www.artic.edu", "openaccess-cdn.clevelandart.org"} or u.username or u.password:
        raise ValueError("unexpected museum image host")
    row.update(owner_priority=True, priority_identifier=source + ":" + identifier,
               discovery_queries=[{"genre": "owner_priority", "term": title}],
               analysis_status="NOT_RUN", publication_status="HOLD")
    return row

def collect_priority_works(catalog, sources, blocked, errors):
    known = {r.get("priority_identifier") for r in catalog.all()}
    for source, identifier, title in PRIORITY_WORKS:
        if source not in sources or source in blocked or source + ":" + identifier in known:
            continue
        try:
            catalog.ingest([priority_museum_work(source, identifier, title)])
        except (ValueError, KeyError, TypeError, OSError) as exc:
            errors.append({"source": source, "stage": "owner_priority", "identifier": identifier,
                           "error": str(exc)})
            if isinstance(exc, (HTTPError, URLError, TimeoutError)):
                blocked.add(source)
        finally:
            time.sleep(1)

def collect_resume(catalog, genres, sources, limit, *, workers=1, metrics=None, web_seeds=False, paintings_only=False):
    """Checkpoint only after records are committed. A failed query never blocks other queries."""
    errors=[]
    consecutive_failures = defaultdict(int)
    blocked = set()
    adapters=SOURCES
    if paintings_only:
        from functools import partial
        adapters={name:partial(SOURCES[name],paintings_only=True) for name in sources}
        if set(sources)-{"cma","aic","met"}:
            raise ValueError("Strict painting mode requires museum adapters with verified medium fields")
    else:
        collect_priority_works(catalog, sources, blocked, errors)
    if web_seeds:
        from thematic_web_seeds import collect as collect_web_seeds
        collect_web_seeds(catalog, genres, sources, blocked, errors)
    if "commons" in sources:
        for genre, category in COMMONS_PAINTING_COLLECTIONS.items():
            if genre not in genres:
                continue
            try:
                collect_commons_collection_page(catalog, genre)
            except (ValueError, KeyError, OSError) as exc:
                errors.append({"source": "commons", "genre": genre,
                               "term": category, "error": str(exc)})
                # Do not retry a throttled or inaccessible source in the same round.
                blocked.add("commons")
                break
            finally:
                time.sleep(1)
    if workers > 1:
        from parallel_discovery import collect
        found, timing = collect(catalog, genres, sources, limit, adapters, pilot.GENRES,
                                blocked=blocked, workers=workers)
        if metrics is not None:
            for key, value in timing.items():
                metrics[key] = value if key == "metadata_workers" else metrics.get(key, 0) + value
        return errors + found
    for genre in genres:
        for term in pilot.GENRES[genre]:
            for name in sources:
                if name in blocked:
                    continue
                page=catalog.next_page(name,genre,term)
                if page>100:
                    continue
                try:
                    rows=list(adapters[name](term,page,limit))
                    for row in rows:
                        row.update(discovery_queries=[{"genre":genre,"term":term}],analysis_status="NOT_RUN",publication_status="HOLD")
                    catalog.ingest(rows)
                    # Even an empty response advances the bounded scan; adapters may filter a full page.
                    catalog.advance(name,genre,term,page+1)
                    consecutive_failures[name] = 0
                except (ValueError, KeyError, OSError) as exc:
                    errors.append({"source":name,"genre":genre,"term":term,"page":page,"error":str(exc)})
                    consecutive_failures[name] += 1
                    limited = isinstance(exc, HTTPError) and exc.code in {403, 429}
                    unavailable = isinstance(exc, (TimeoutError, URLError)) and consecutive_failures[name] >= 2
                    if limited or unavailable or consecutive_failures[name] >= 3:
                        blocked.add(name)
                        errors.append({"source": name, "stage": "cooldown", "page": page})
                finally:
                    time.sleep(1)
    return errors

def balanced(rows):
    groups=defaultdict(deque)
    for row in rows:
        if row.get("owner_priority") is True or row.get("web_seed") is True:
            yield row
            continue
        queries=row.get("discovery_queries") or [{"genre":"unknown"}]
        key=(queries[0]["genre"],row.get("source","unknown"))
        groups[key].append(row)
    while groups:
        for key in list(groups):
            yield groups[key].popleft()
            if not groups[key]: del groups[key]

def valid_preview(row, directory):
    name = row.get("preview_file") or ""
    if not re.fullmatch(r"[a-f0-9]{64}\.jpg", name):
        return False
    root = directory.resolve()
    path = (root / name).resolve()
    if path.parent != root:
        return False
    try:
        size = path.stat().st_size
        return (path.is_file() and 0 < size <= 8_000_000 and size == row.get("preview_bytes")
                and hashlib.sha256(path.read_bytes()).hexdigest() == row.get("preview_sha256"))
    except OSError:
        return False


def write_preview(row, image, directory, source_digest):
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / (source_digest + ".jpg")
    image.thumbnail((1200, 1200))
    tmp = path.with_suffix(".tmp")
    image.save(tmp, "JPEG", quality=92)
    tmp.replace(path)
    row.update(preview_file=path.name, preview_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
               preview_bytes=path.stat().st_size)


def run_analysis(catalog,vision,budget,preview_dir=None,*,exclude_sampled=()):
    from PIL import Image,ImageOps
    Image.MAX_IMAGE_PIXELS=25_000_000
    rows=catalog.all()
    seen=[(r["id"],int(r["ahash"],16),r["ratio"]) for r in rows
          if r.get("analysis_status")=="VISUAL_V2_UNCALIBRATED" and "ahash" in r]
    stats = {"image_attempts": 0, "bytes_downloaded": 0, "new_visual": 0, "previews_recovered": 0}
    excluded=set(exclude_sampled)
    stats["historical_samples_skipped"]=0
    exact = {r["sha256"]: r["id"] for r in rows
             if r.get("analysis_status") == "VISUAL_V2_UNCALIBRATED" and "sha256" in r}
    blocked_hosts = set()
    host_failures = defaultdict(int)
    for row in balanced(sorted(rows,key=lambda r:(r.get("analysis_attempts",0),r["id"]))):
        if row["id"] in excluded and row.get("analysis_status") != "VISUAL_V2_UNCALIBRATED":
            stats["historical_samples_skipped"] += 1
            continue
        if not row.get("download_allowed"):
            if row.get("analysis_status")!="REFERENCE_ONLY":
                row["analysis_status"]="REFERENCE_ONLY"; catalog.put(row)
            continue
        repair = row.get("analysis_status") == "VISUAL_V2_UNCALIBRATED"
        if row.get("analysis_status") == "POSSIBLE_DUPLICATE":
            continue
        if repair and (preview_dir is None or valid_preview(row, preview_dir)):
            continue
        if row.get("analysis_attempts",0)>=3 or row.get("retry_at", 0) > time.time() or stats["image_attempts"]>=budget: continue
        host = urlsplit(row["image_url"]).hostname
        if host in blocked_hosts:
            continue
        stats["image_attempts"] += 1
        row["analysis_attempts"]=row.get("analysis_attempts",0)+1
        try:
            if row.get("source") == "SMK National Gallery of Denmark":
                from smk_asset_probe import eligible, fetch, CAP, RIGHTS
                from originals_verify import verify
                permitted = eligible({"id": row["id"].removeprefix("smk:"),
                    "public_domain": row.get("reported_public_domain"),
                    "rights": row.get("reported_license"), "image_thumbnail": row["image_url"]})
                if not permitted or row.get("rights_evidence") != "SMK public_domain=true; " + RIGHTS:
                    raise ValueError("SMK asset permission or URL mismatch")
                raw = fetch(permitted, CAP)
                verify(raw)
            elif row.get("source") == "NGA":
                from nga_asset_probe import permitted, download, CAP
                from originals_verify import verify
                if not permitted(row) or row.get("rights_evidence") != "NGA official published_images.csv openaccess=1":
                    raise ValueError("NGA asset permission or URL mismatch")
                raw=download(row["image_url"],CAP)
                if max(verify(raw)["pixels"])>1600:
                    raise ValueError("unexpected NGA derivative dimensions")
            else:
                raw=pilot.fetch(row["image_url"], timeout=10)
            host_failures[host] = 0
            stats["bytes_downloaded"] += len(raw)
            digest=hashlib.sha256(raw).hexdigest()
            with Image.open(io.BytesIO(raw)) as im:
                im=ImageOps.exif_transpose(im).convert("RGB")
                if repair:
                    if digest != row.get("sha256"):
                        raise ValueError("Source image changed since visual analysis")
                    write_preview(row, im, preview_dir, digest)
                    stats["previews_recovered"] += 1
                    for key in ("analysis_error", "analysis_attempts", "retry_at"):
                        row.pop(key, None)
                    continue
                h=pilot.ahash(im); ratio=im.width/im.height
                match=exact.get(digest) or pilot.duplicate(h,ratio,seen)
                row.update(sha256=digest,pixels=list(im.size),ahash=format(h,"064x"),ratio=ratio)
                if match:
                    row.update(analysis_status="POSSIBLE_DUPLICATE",duplicate_of=match)
                else:
                    row.update(vision.analyze(im))
                    if preview_dir is not None:
                        write_preview(row, im, preview_dir, digest)
                    seen.append((row["id"],h,ratio))
                    exact[digest] = row["id"]
                    stats["new_visual"] += 1
                row.pop("analysis_error",None)
            row.pop("analysis_attempts",None)
            row.pop("retry_at", None)
        except Exception as e:
            if isinstance(e, (URLError, TimeoutError)):
                host_failures[host] += 1
                if getattr(e, "code", None) in (403, 429) or host_failures[host] >= 2:
                    blocked_hosts.add(host)
            if not repair:
                row["analysis_status"] = "ERROR"
            row.update(analysis_error=str(e),
                       retry_at=time.time() + 300 * 2 ** (row["analysis_attempts"] - 1))
        finally:
            catalog.put(row)
            time.sleep(0.5)
    stats["image_hosts_on_cooldown"] = sorted(host for host in blocked_hosts if host)
    return stats

def report(catalog,errors,preview_dir=None):
    rows=catalog.all()
    ranked=[r for r in rows if r.get("analysis_status")=="VISUAL_V2_UNCALIBRATED"]
    ranked.sort(key=lambda r:r["aesthetic_raw"],reverse=True)
    for row in ranked:
        row["corroborated_genres"] = editorial.corroborated_genres(row)
    by_genre = {}
    editorial_by_genre = {}
    corroborated_by_genre = {}
    for genre in pilot.GENRES:
        cohort = [r for r in ranked if genre in r.get("subject_tags", []) + r.get("mood_tags", []) or
                  any(q["genre"] == genre for q in r.get("discovery_queries", []))]
        by_genre[genre] = [r["id"] for r in cohort[:25]]
        corroborated = [r for r in cohort if genre in r["corroborated_genres"]]
        corroborated_by_genre[genre] = [r["id"] for r in corroborated[:50]]
        scores = editorial.artwork_score(corroborated)
        editorial_by_genre[genre] = dict(sorted(scores.items(), key=lambda item: -item[1])[:50])
    source_counts={}
    for row in rows:
        counts=source_counts.setdefault(row.get("source","unknown"),{"catalog":0,"visual":0,"reference_only":0,"errors":0})
        counts["catalog"]+=1
        counts["visual"]+=row.get("analysis_status")=="VISUAL_V2_UNCALIBRATED"
        counts["reference_only"]+=not row.get("download_allowed")
        counts["errors"]+=row.get("analysis_status")=="ERROR"
    if preview_dir is not None:
        for row in ranked:
            row["preview_available"] = valid_preview(row, preview_dir)
    previews = sum(row.get("preview_available", bool(row.get("preview_file"))) for row in ranked)
    return {"schema":2,"source_counts":source_counts,"counts":{"catalog":len(rows),"visual":len(ranked),
             "reference_only":sum(not r.get("download_allowed") for r in rows),
             "possible_duplicates":sum(r.get("analysis_status")=="POSSIBLE_DUPLICATE" for r in rows),
             "errors":sum(r.get("analysis_status")=="ERROR" for r in rows),
             "retry_exhausted":sum(r.get("analysis_status")=="ERROR" and r.get("analysis_attempts",0)>=3 for r in rows),
             "previews":previews,
             "previews_unavailable":len(ranked) - previews if preview_dir is not None else None},
             "top_aesthetic":[r["id"] for r in ranked[:50]],"by_discovery_or_visual_genre":by_genre,
             "editorial_rank_within_genre":editorial_by_genre,"corroborated_by_genre":corroborated_by_genre,
             "source_errors":errors,"records":rows,"social_model":"UNVALIDATED","publishing":"DISABLED"}

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--genres",nargs="+",choices=list(pilot.GENRES),default=list(pilot.GENRES))
    p.add_argument("--sources",nargs="+",choices=list(SOURCES),default=list(SOURCES))
    p.add_argument("--limit",type=int,default=3,choices=range(1,21),metavar="1..20")
    p.add_argument("--page",type=int,default=1,choices=range(1,101),metavar="1..100")
    p.add_argument("--max-images",type=int,default=20,choices=range(1,201),metavar="1..200")
    p.add_argument("--db",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--preview-dir",type=Path)
    p.add_argument("--vision",action="store_true")
    p.add_argument("--nga-cache",type=Path,help="Local official NGA objects.csv and published_images.csv")
    p.add_argument("--rounds",type=int,default=1,choices=range(1,9))
    p.add_argument("--metadata-workers",type=int,default=1,choices=range(1,5),help="Independent metadata providers; image checks unchanged")
    p.add_argument("--web-seeds",action="store_true",help="Include exact museum works discovered on the web")
    p.add_argument("--paintings-only",action="store_true",help="Require explicit museum painting classification; use a fresh catalog")
    p.add_argument("--exclude-sampled",type=Path,help="Exploration only: skip historical verified IDs, not an archive exclusion")
    p.add_argument("--resume",action="store_true",help="Resume each source/genre/query from a persistent page cursor")
    a=p.parse_args()
    # Do not place image bytes or catalog in a tracked project folder.
    for name,path in (("preview-dir",a.preview_dir),("db",a.db),("out",a.out)):
        if path and path.resolve().is_relative_to(Path(__file__).resolve().parents[2]):
            p.error(name+" must be outside repository")
    started = time.monotonic()
    stats = {}
    if a.rounds > 1 and not a.resume:
        p.error("--rounds requires --resume")
    if a.paintings_only and (not a.resume or a.db.exists() or a.nga_cache or set(a.sources)-{"cma","aic","met"}):
        p.error("--paintings-only requires --resume, a fresh catalog and CMA/AIC/MET only")
    cat=Catalog(a.db)
    funcs=[(lambda term,page,limit,fn=SOURCES[name]:fn(term,a.page,limit)) for name in a.sources]
    for name,fn in zip(a.sources,funcs): fn.__name__=name
    if a.resume:
        errors = []
        for _ in range(a.rounds):
            errors.extend(collect_resume(cat,a.genres,a.sources,a.limit,workers=a.metadata_workers,metrics=stats,web_seeds=a.web_seeds,paintings_only=a.paintings_only))
    else:
        rows,errors=pilot.collect(a.genres,a.limit,1,funcs)
        cat.ingest(rows)
    if a.nga_cache:
        from nga_catalog import catalog_rows
        try:
            rows=list(catalog_rows(a.nga_cache/"objects.csv",a.nga_cache/"published_images.csv"))
            for row in rows:
                row.update(analysis_status="NOT_RUN",publication_status="HOLD")
            cat.ingest(rows)
        except (OSError,ValueError,KeyError) as exc:
            errors.append({"source":"nga","stage":"local_catalog","error":type(exc).__name__})
    excluded=[]
    if a.exclude_sampled:
        if not a.paintings_only:
            p.error("--exclude-sampled is only for fresh strict-painting exploration")
        ledger=json.loads(a.exclude_sampled.read_text(encoding="utf-8"))
        excluded=ledger.get("sampled_ids",[])
        if ledger.get("schema")!=1 or not isinstance(excluded,list) or len(excluded)>100000 or any(not isinstance(i,str) or not re.fullmatch(r"(aic|cma|met):[0-9]+",i) for i in excluded) or len(set(excluded))!=len(excluded):
            raise ValueError("Invalid sampled ID ledger")
    if a.vision:
        try: stats.update(run_analysis(cat,AestheticVision(),a.max_images,a.preview_dir,exclude_sampled=excluded))
        except Exception as e: errors.append({"stage":"vision","error":str(e)})
    data=report(cat,errors,a.preview_dir)
    data["cycle"] = {**stats, "elapsed_seconds": round(time.monotonic() - started, 2)}
    cat.close()
    a.out.parent.mkdir(parents=True,exist_ok=True)
    tmp=a.out.with_suffix(".tmp")
    tmp.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding="utf-8")
    tmp.replace(a.out)
    print(json.dumps(data["counts"]))
    if not data["counts"]["catalog"] or (a.vision and not data["counts"]["visual"]):
        raise SystemExit(2)

if __name__=="__main__":
    main()
