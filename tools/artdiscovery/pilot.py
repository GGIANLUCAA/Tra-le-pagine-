"""Independent ArtDiscovery pilot. No uploads, publishing, or paid API calls."""
import argparse
import hashlib
import io
import json
import math
import time
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

GENRES = {
    "surreale": ["surrealism", "dream allegory", "fantastic vision"],
    "assurdo": ["grotesque", "fantastic creatures", "bizarre allegory"],
    "bambini": ["children", "child playing"],
    "donne": ["woman", "women"],
    "anziani": ["old man", "old woman"],
    "famiglia": ["family", "mother and child"],
    "animali": ["animals", "birds"],
    "paesaggi": ["landscape", "seascape"],
    "mistero": ["night", "symbolism"],
    "vita_quotidiana": ["domestic life", "market"],
    "bambini_infanzia": ["children in painting","enfants peinture"],
    "fanciulli_ragazzi": ["young boys in painting","garçons peinture"],
    "donne_anziane": ["elderly women portrait painting","vieille femme portrait peint"],
    "uomini_anziani": ["elderly men portrait painting","vieil homme portrait peint"],
    "giovani_donne_fanciulle": ["young women portrait painting","jeune fille peinture"],
    "donne_piedi_scalzi": ["barefoot women in painting","femmes pieds nus peinture"],
    "baci_amori_abbracci": ["kiss lovers embrace painting","baiser amoureux peinture"],
    "madri_figli": ["mother and child painting","madre e hijo pintura"],
    "animali": ["animal painting","peinture animaux"],
    "gatti_animali_misteriosi": ["cats in painting mysterious animals","chats peinture animaux mystérieux"],
    "figure_mitologiche": ["mythological figure painting","figura mitológica pintura"],
    "demoni_inferi": ["demons infernal painting","démons peinture infernale"],
    "angeli_celesti": ["angels celestial painting","ángeles pintura"],
    "morte_aldila_trapasso": ["death afterlife painting","muerte más allá pintura"],
    "paura_terrore_inquietudine": ["fear terror unsettling painting","peinture peur terreur inquiétante"],
    "inquietanti_enigmatici": ["enigmatic unsettling painting","tableau énigmatique inquiétant"],
    "assurdi_strani_bizzarri": ["absurd bizarre painting","peinture absurde bizarre"],
    "mostri_creature_fantastiche": ["monsters fantastic creatures painting","monstres créatures fantastiques peinture"],
    "alchimia_magia_esoterismo": ["alchemy magic esoteric painting","alchimie magie peinture ésotérique"],
    "streghe_donne_misteriose": ["witch sorceress painting","sorcière peinture"],
    "pachamama_madre_terra": ["Pachamama Mother Earth painting","Madre Tierra pintura"],
    "terra_natura_aldila": ["nature earth afterlife painting","naturaleza tierra más allá pintura"],
    "foreste_incantate_natura_spirituale": ["enchanted forest spiritual nature painting","forêt enchantée peinture spirituelle"],
    "solitudine_malinconia_visioni": ["solitude melancholy inner vision painting","solitude mélancolie peinture"],
    "surrealismo_sogni_incubi": ["surrealist dream nightmare painting","surrealismo sueños pesadillas pintura"],
}
SUBJECTS = {"bambini":"children", "donne":"adult women", "uomini":"adult men",
            "anziani":"elderly people", "famiglia":"a family", "animali":"animals",
            "paesaggio":"a landscape", "interno":"an indoor scene", "ritratto":"a portrait"}
MOODS = {"surreale":"surreal dreamlike atmosphere", "assurdo":"absurd bizarre imagery",
         "malinconico":"melancholy", "poetico":"poetic atmosphere", "misterioso":"mystery",
         "luminoso":"luminous atmosphere", "fiabesco":"fairytale atmosphere",
         "drammatico":"dramatic atmosphere", "tenero":"tenderness"}
# Contrasts against plausible lookalikes, not generic negation. These
# are provisional visual prompts, not evidence of art-historical movements.
MOOD_CONTRASTS = {
    "surreale": ("an artwork with dreamlike impossible juxtapositions, uncanny space or transformed reality",
                 "an ordinary realistic portrait, landscape or everyday scene in a plausible world"),
    "assurdo": ("an artwork featuring bizarre incongruous objects or impossible creatures, absurd visual humor",
                "a conventional coherent scene, ordinary portrait or realistic landscape"),
}

AESTHETIC = {
    "beauty_proxy": ("an aesthetically striking, beautifully composed artwork", "an unremarkable poorly composed artwork"),
    "emotion_proxy": ("an emotionally evocative expressive artwork", "an emotionally neutral artwork"),
    "social_proxy": ("an arresting artwork with a clear focal point and intriguing subject", "a visually confusing artwork with no focal point"),
    "motion_proxy": ("an artwork with spatial depth and meaningful gestures or implied motion", "a flat static decorative pattern"),
}
FIELDS = "id,title,artist_display,date_display,image_id,is_public_domain,artwork_type_title"
UA = "ArtDiscoveryPilot/1.0 (bounded museum API research)"
def fetch(url, cap=20_000_000, *, timeout=20):
    with urlopen(Request(url, headers={"User-Agent":UA}), timeout=timeout) as res:
        data = res.read(cap+1)
        if len(data)>cap:
            raise ValueError("response exceeds cap")
        return data

def api(base, params):
    return json.loads(fetch(base+"?"+urlencode(params), 5_000_000))

def chicago(term, page, limit):
    doc=api("https://api.artic.edu/api/v1/artworks/search",
            {"q":term,"page":page,"limit":limit,"fields":FIELDS})
    for x in doc.get("data",[]):
        image=x.get("image_id")
        if not image: continue
        yield {"id":"aic:"+str(x["id"]), "title":x.get("title"), "artist":x.get("artist_display"),
               "date":x.get("date_display"), "source":"AIC",
               "source_url":"https://www.artic.edu/artworks/"+str(x["id"]),
               "image_url":"https://www.artic.edu/iiif/2/"+image+"/full/843,/0/default.jpg",
               "rights_evidence":"AIC is_public_domain=true" if x.get("is_public_domain") is True else None,
               "download_allowed":x.get("is_public_domain") is True}

def cleveland(term, page, limit):
    doc=api("https://openaccess-api.clevelandart.org/api/artworks/",
            {"q":term,"skip":(page-1)*limit,"limit":limit,"has_image":1})
    for x in doc.get("data",[]):
        image=(x.get("images") or {}).get("web") or {}
        if not image.get("url"): continue
        creators=x.get("creators") or []
        allowed=x.get("share_license_status")=="CC0"
        yield {"id":"cma:"+str(x["id"]), "title":x.get("title"),
               "artist":"; ".join(c.get("description","") for c in creators),
               "date":x.get("creation_date"),"source":"CMA",
               "source_url":"https://www.clevelandart.org/art/"+x["accession_number"],
               "image_url":image["url"], "rights_evidence":"CMA CC0" if allowed else None,
               "download_allowed":allowed}

def collect(genres, limit, pages, sources):
    records,errors={},[]
    for genre in genres:
        for term in GENRES[genre]:
            for source in sources:
                for page in range(1,pages+1):
                    try:
                        rows=list(source(term,page,limit))
                        for row in rows:
                            key=row["id"]
                            if key not in records:
                                records[key]={**row,"discovery_queries":[],"analysis_status":"NOT_RUN",
                                              "publication_status":"HOLD"}
                            query={"genre":genre,"term":term}
                            if query not in records[key]["discovery_queries"]:
                                records[key]["discovery_queries"].append(query)
                    except Exception as e:
                        errors.append({"source":source.__name__,"term":term,"page":page,"error":str(e)})
                        break
                    finally:
                        time.sleep(1)
    return list(records.values()),errors

def ahash(img):
    pixels=list(img.convert("L").resize((16,16)).getdata())
    avg=sum(pixels)/len(pixels)
    return sum((p>=avg)<<i for i,p in enumerate(pixels))

def duplicate(h, ratio, seen):
    return next((key for key,old,r in seen if (h^old).bit_count()<=12 and abs(math.log(ratio/r))<0.08),None)

class Vision:
    def __init__(self):
        import torch
        from transformers import CLIPModel, CLIPProcessor
        self.torch=torch
        name="openai/clip-vit-base-patch32"
        self.model=CLIPModel.from_pretrained(name).eval()
        self.processor=CLIPProcessor.from_pretrained(name)
        self.groups={}
        for group, vocab in [("subject_tags",SUBJECTS),("mood_tags",MOODS)]:
            self.groups[group]={key:(f"an artwork depicting {value}",f"an artwork without {value}") for key,value in vocab.items()}
        self.groups["mood_tags"].update(MOOD_CONTRASTS)
        self.groups["proxies"]=AESTHETIC
        self.pairs=[pair for group in self.groups.values() for pair in group.values()]
    def analyze(self,img):
        prompts=[p for pair in self.pairs for p in pair]
        inputs=self.processor(text=prompts,images=img,return_tensors="pt",padding=True)
        with self.torch.no_grad():
            logits=self.model(**inputs).logits_per_image.reshape(-1,2)
            margins=(logits[:,0]-logits[:,1]).tolist()
        return self.interpret_margins(margins)

    def interpret_margins(self, margins):
        i=0
        result={}
        for group,values in self.groups.items():
            items={}
            for key in values:
                items[key]=round(margins[i],3)
                i+=1
            if group=="proxies":
                result["visual_proxy_margins"]=items
            else:
                result[group]=[key for key,val in sorted(items.items(),key=lambda x:-x[1]) if val>1][:5]
                result[group+"_margins"]=items
        result["model"]="openai/clip-vit-base-patch32"
        result["analysis_status"]="VISUAL_PROXY_UNCALIBRATED"
        return result

def analyze(records, max_images, vision):
    from PIL import Image, ImageOps
    Image.MAX_IMAGE_PIXELS=25_000_000
    seen=[]
    attempts=0
    for row in records:
        if not row["download_allowed"]:
            row["analysis_status"]="REFERENCE_ONLY"
            continue
        if attempts>=max_images: break
        attempts+=1
        try:
            raw=fetch(row["image_url"])
            with Image.open(io.BytesIO(raw)) as im:
                im=ImageOps.exif_transpose(im).convert("RGB")
                row["sha256"]=hashlib.sha256(raw).hexdigest()
                row["pixels"]=list(im.size)
                h=ahash(im)
                ratio=im.width/im.height
                match=duplicate(h,ratio,seen)
                if match:
                    row.update(analysis_status="POSSIBLE_DUPLICATE",duplicate_of=match)
                    continue
                row.update(vision.analyze(im))
                seen.append((row["id"],h,ratio))
        except Exception as e:
            row.update(analysis_status="ERROR",analysis_error=str(e))
        finally:
            time.sleep(0.5)

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--genres",nargs="+",choices=list(GENRES),default=list(GENRES))
    p.add_argument("--limit",type=int,default=5,choices=range(1,21),metavar="1..20")
    p.add_argument("--pages",type=int,default=1,choices=range(1,4))
    p.add_argument("--max-images",type=int,default=30,choices=range(1,201),metavar="1..200")
    p.add_argument("--vision",action="store_true")
    p.add_argument("--out",type=Path,default=Path("artdiscovery-pilot.json"))
    a=p.parse_args()
    records,errors=collect(a.genres,a.limit,a.pages,[chicago,cleveland])
    if a.vision:
        try: analyze(records,a.max_images,Vision())
        except Exception as e: errors.append({"stage":"vision","error":str(e)})
    report={"schema":1,"records":records,"errors":errors,
            "counts":{"discovered":len(records),"visual":sum(r["analysis_status"]=="VISUAL_PROXY_UNCALIBRATED" for r in records),
                      "reference_only":sum(not r["download_allowed"] for r in records)},
            "social_model":"UNVALIDATED","publishing":"DISABLED"}
    a.out.parent.mkdir(parents=True,exist_ok=True)
    tmp=a.out.with_suffix(a.out.suffix+".tmp")
    tmp.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    tmp.replace(a.out)
    print(json.dumps(report["counts"]))
    if not records or (a.vision and not report["counts"]["visual"]):
        raise SystemExit(2)
if __name__=="__main__":
    main()
